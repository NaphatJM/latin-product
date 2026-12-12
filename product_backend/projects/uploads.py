import hashlib
import uuid
from datetime import datetime
from datetime import timedelta
from io import BytesIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count
from django.db.models import Exists
from django.db.models import Max
from django.db.models import OuterRef
from django.db.models import Q
from django.utils import timezone
from PIL import Image

from .models import TERMINAL_JOB_STATES
from .models import Asset
from .models import Job
from .models import Project
from .models import UploadSession
from .upload_storage import ObjectMissingError
from .upload_storage import StorageUnavailableError
from .upload_storage import storage


MAX_BYTES = 10 * 1024 * 1024
FORMATS = {'image/jpeg': 'JPEG', 'image/png': 'PNG', 'image/webp': 'WEBP'}
RETENTION = timedelta(hours=24)
RAW_PHOTO_RETENTION = timedelta(days=7)
ABANDONED_PHOTO_RETENTION = timedelta(hours=24)
VALIDATION_ERRORS = {'upload_too_large': 413, 'upload_length_mismatch': 422, 'invalid_media': 422, 'image_dimensions_exceeded': 413}


class UploadError(Exception):
    def __init__(self, code: str, status: int):
        self.code = code
        self.status = status


def validate_image(data: bytes, media_type: str) -> dict[str, int]:
    try:
        with Image.open(BytesIO(data), formats=list(FORMATS.values())) as image:
            width, height = image.size
            if image.format != FORMATS[media_type] or getattr(image, 'n_frames', 1) != 1:
                raise UploadError('invalid_media', 422)
            if max(width, height) > 8192 or width * height > 20_000_000:
                raise UploadError('image_dimensions_exceeded', 413)
            image.verify()
        with Image.open(BytesIO(data), formats=list(FORMATS.values())) as image:
            image.load()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise UploadError('invalid_media', 422) from exc
    return {'width': width, 'height': height}


@transaction.atomic
def start_upload(owner, project_id: uuid.UUID, media_type: str, size: int):
    user_model = get_user_model()
    if not user_model.objects.select_for_update().filter(pk=owner.pk, is_active=True).first():
        raise UploadError('authentication_required', 401)
    project = Project.objects.select_for_update().filter(pk=project_id, owner=owner).first()
    if project is None:
        raise UploadError('not_found', 404)
    now = timezone.now()
    sessions = UploadSession.objects.filter(owner=owner)
    if (
        sessions.filter(created_at__gte=now - timedelta(hours=1)).count() >= 20
        or sessions.filter(expires_at__gt=now, asset__isnull=True).count() >= 10
    ):
        raise UploadError('upload_limit', 429)
    ttl = settings.UPLOAD_URL_SECONDS
    if not 1 <= ttl <= 3600:
        raise StorageUnavailableError
    session_id = uuid.uuid4()
    staging_key = f'staging/{project.pk}/{session_id}'
    expires = now + timedelta(seconds=ttl)
    url = storage().sign('put_object', staging_key, ttl, ContentType=media_type, ContentLength=size)
    session = UploadSession.objects.create(
        id=session_id,
        owner=owner,
        project=project,
        staging_key=staging_key,
        verified_key=f'verified/{project.pk}/{session_id}',
        claimed_media_type=media_type,
        expected_bytes=size,
        expires_at=expires,
    )
    return session, url


def complete_upload(owner, session_id: uuid.UUID) -> Asset:
    result = finalize_upload(owner, session_id)
    if isinstance(result, UploadError):
        raise result
    return result


@transaction.atomic
def finalize_upload(owner, session_id: uuid.UUID) -> Asset | UploadError:
    session = (
        UploadSession.objects.select_for_update(of=('self',))
        .filter(
            pk=session_id,
            project__owner=owner,
            project__owner__is_active=True,
        )
        .first()
    )
    if session is None or session.project_id is None:
        raise UploadError('not_found', 404)
    if session.asset_id:
        asset = Asset.objects.get(pk=session.asset_id)
        expiry = source_expiration(asset)
        if asset.source_deleted_at is not None or (expiry is not None and expiry <= timezone.now()):
            raise UploadError('upload_expired', 409)
        return asset
    if session.expires_at <= timezone.now():
        raise UploadError('upload_expired', 409)
    if session.validation_error:
        raise UploadError(session.validation_error, VALIDATION_ERRORS[session.validation_error])
    adapter = storage()
    try:
        # Recover the immutable snapshot first if a prior DB commit failed.
        data = adapter.read(session.verified_key, MAX_BYTES + 1)
    except ObjectMissingError:
        try:
            data = adapter.read(session.staging_key, MAX_BYTES + 1)
        except ObjectMissingError as exc:
            raise UploadError('upload_missing', 409) from exc
    try:
        if len(data) > MAX_BYTES:
            raise UploadError('upload_too_large', 413)
        if len(data) != session.expected_bytes:
            raise UploadError('upload_length_mismatch', 422)
        metadata = validate_image(data, session.claimed_media_type)
    except UploadError as exc:
        session.validation_error = exc.code
        session.save(update_fields=['validation_error'])
        return exc
    adapter.freeze(session.verified_key, data, session.claimed_media_type)
    asset = Asset.objects.create(
        project_id=session.project_id,
        storage_key=session.verified_key,
        media_type=session.claimed_media_type,
        bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        metadata=metadata,
    )
    session.asset = asset
    session.save(update_fields=['asset'])
    return asset


def cleanup_uploads(limit: int) -> tuple[int, int]:
    cutoff = timezone.now() - RETENTION
    eligible = UploadSession.objects.filter(cleaned_at__isnull=True, created_at__lte=cutoff, expires_at__lte=timezone.now())
    ids = list(eligible.order_by('created_at').values_list('pk', flat=True)[:limit])
    removed = failed = 0
    adapter = storage()
    for session_id in ids:
        try:
            with transaction.atomic():
                session = eligible.select_for_update(skip_locked=True).filter(pk=session_id).first()
                if session is None:
                    continue
                if not Asset.objects.filter(storage_key=session.staging_key).exists():
                    adapter.delete(session.staging_key)
                if not session.asset_id and not Asset.objects.filter(storage_key=session.verified_key).exists():
                    adapter.delete(session.verified_key)
                session.cleaned_at = timezone.now()
                session.save(update_fields=['cleaned_at'])
            removed += 1
        except StorageUnavailableError:
            failed += 1
    return removed, failed


def due_source_photos():
    now = timezone.now()
    jobs = Job.objects.filter(source_asset_id=OuterRef('pk'))
    protected_jobs = jobs.filter(~Q(status__in=TERMINAL_JOB_STATES) | Q(finished_at__gt=now - RAW_PHOTO_RETENTION) | Q(finished_at__isnull=True))
    return Asset.objects.filter(
        (Exists(jobs) & ~Exists(protected_jobs)) | (~Exists(jobs) & Q(created_at__lte=now - ABANDONED_PHOTO_RETENTION)),
        project__isnull=False,
        uploadsession__isnull=False,
        source_deleted_at__isnull=True,
        scene_references__isnull=True,
        jobstage__isnull=True,
    )


def source_expiration(asset: Asset) -> datetime | None:
    if asset.media_type not in FORMATS or not UploadSession.objects.filter(asset=asset).exists():
        return None
    if asset.scene_references.exists() or asset.jobstage_set.exists():
        return None
    jobs = Job.objects.filter(source_asset=asset).aggregate(
        count=Count('pk'),
        protected=Count('pk', filter=~Q(status__in=TERMINAL_JOB_STATES) | Q(finished_at__isnull=True)),
        latest=Max('finished_at'),
    )
    if not jobs['count']:
        return asset.created_at + ABANDONED_PHOTO_RETENTION
    if jobs['protected']:
        return None
    return jobs['latest'] + RAW_PHOTO_RETENTION


def cleanup_source_photos(limit: int) -> tuple[int, int]:
    eligible = due_source_photos()
    candidates = list(eligible.order_by('created_at', 'pk').values_list('pk', 'project_id')[:limit])
    removed = failed = 0
    adapter = storage()
    for asset_id, project_id in candidates:
        try:
            with transaction.atomic():
                if Project.objects.select_for_update(skip_locked=True).filter(pk=project_id).first() is None:
                    continue
                asset = eligible.filter(pk=asset_id).first()
                if asset is None:
                    continue
                adapter.delete(asset.storage_key)
                asset.source_deleted_at = timezone.now()
                asset.save(update_fields=['source_deleted_at'])
            removed += 1
        except StorageUnavailableError:
            failed += 1
    return removed, failed
