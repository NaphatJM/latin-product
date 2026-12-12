import json
import logging
from datetime import UTC
from datetime import datetime
from datetime import timedelta
from pathlib import Path
from uuid import UUID
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core import signing
from django.db.models import Q
from django.http import FileResponse
from django.http import HttpRequest
from django.http import HttpResponse
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_GET
from django.views.decorators.http import require_http_methods
from django.views.decorators.http import require_POST
from rest_framework import serializers

from .glb import GLB_MEDIA_TYPE
from .limits import ResourceLimitError
from .models import Asset
from .models import Project
from .models import Scene
from .rooms import RoomError
from .scene_saves import InvalidSceneObjectError
from .scene_saves import RevisionConflictError
from .scene_saves import RevisionInput
from .scene_saves import placeable_variants
from .scene_saves import save_revision
from .services import SceneExistsError
from .services import create_manual_scene
from .services import create_project
from .upload_storage import StorageUnavailableError
from .upload_storage import storage
from .uploads import FORMATS
from .uploads import MAX_BYTES
from .uploads import UploadError
from .uploads import complete_upload
from .uploads import source_expiration
from .uploads import start_upload


logger = logging.getLogger(__name__)


class ProjectInput(serializers.Serializer):
    name = serializers.CharField(max_length=255, allow_blank=False, trim_whitespace=True)


class UploadInput(serializers.Serializer):
    project_id = serializers.UUIDField()
    media_type = serializers.CharField(trim_whitespace=False)
    bytes = serializers.IntegerField(min_value=1)

    def to_internal_value(self, data):
        if (
            set(data) != {'project_id', 'media_type', 'bytes'}
            or not isinstance(data.get('project_id'), str)
            or not isinstance(data.get('media_type'), str)
            or type(data.get('bytes')) is not int
        ):
            raise serializers.ValidationError('Invalid upload request.')
        return super().to_internal_value(data)


@require_GET
def manual_preview(request: HttpRequest) -> FileResponse:
    return FileResponse(Path(__file__).with_name('manual_preview.html').open('rb'), content_type='text/html; charset=utf-8')


def body(request: HttpRequest) -> dict:
    try:
        data = json.loads(request.body)
        if not isinstance(data, dict):
            raise ValueError
        return data
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError('Invalid JSON object') from exc


def authorized(request: HttpRequest) -> bool:
    return bool(request.user.is_authenticated and request.user.is_active)


def project_json(project: Project) -> dict:
    updated_at = project.updated_at
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=ZoneInfo(settings.TIME_ZONE))
    return {
        'id': str(project.pk),
        'name': project.name,
        'current_scene_id': str(project.current_scene_id) if project.current_scene_id else None,
        'updated_at': updated_at.astimezone(UTC).isoformat().replace('+00:00', 'Z'),
    }


@require_http_methods(['GET', 'POST'])
def projects(request: HttpRequest) -> HttpResponse:
    if not authorized(request):
        return JsonResponse({'detail': 'Authentication required.'}, status=401)
    assert request.user.pk is not None
    if request.method == 'POST':
        try:
            data = body(request)
        except ValueError:
            return JsonResponse({'detail': 'Invalid JSON object.'}, status=400)
        serializer = ProjectInput(data=data)
        if set(data) != {'name'} or not isinstance(data.get('name'), str) or not serializer.is_valid():
            return JsonResponse({'detail': 'Invalid project name.'}, status=400)
        try:
            project = create_project(request.user.pk, serializer.validated_data['name'])
        except ResourceLimitError as exc:
            return upload_error(str(exc), 429)
        return JsonResponse(project_json(project), status=201)
    try:
        limit = min(max(int(request.GET.get('limit', '20')), 1), 100)
        query = Project.objects.filter(owner_id=request.user.pk).order_by('-updated_at', '-id')
        cursor = request.GET.get('cursor')
        if cursor:
            value = signing.loads(cursor, salt='project-cursor')
            if not isinstance(value, list) or len(value) != 2:
                raise ValueError
            query = query.filter(Q(updated_at__lt=value[0]) | Q(updated_at=value[0], id__lt=value[1]))
        rows = list(query[: limit + 1])
    except ValueError, TypeError, signing.BadSignature:
        return JsonResponse({'detail': 'Invalid pagination.'}, status=400)
    next_cursor = None
    if len(rows) > limit:
        next_cursor = signing.dumps([rows[limit - 1].updated_at.isoformat(), str(rows[limit - 1].pk)], salt='project-cursor')
    return JsonResponse({'items': [project_json(p) for p in rows[:limit]], 'next_cursor': next_cursor})


@require_GET
def project_detail(request: HttpRequest, project_id: str) -> HttpResponse:
    if not authorized(request):
        return JsonResponse({'detail': 'Authentication required.'}, status=401)
    return JsonResponse(project_json(get_object_or_404(Project, pk=project_id, owner=request.user)))


@require_POST
def manual_scene(request: HttpRequest, project_id: str) -> HttpResponse:
    if not authorized(request):
        return JsonResponse({'detail': 'Authentication required.'}, status=401)
    project = get_object_or_404(Project, pk=project_id, owner=request.user)
    try:
        manifest = create_manual_scene(project, request.user, body(request))
    except SceneExistsError:
        return JsonResponse({'detail': 'Project already has a scene.'}, status=409)
    except ValueError, RoomError:
        return JsonResponse({'detail': 'Invalid room.'}, status=400)
    return JsonResponse(manifest, status=201)


@require_http_methods(['GET', 'PATCH'])
def scene_detail(request: HttpRequest, scene_id: UUID) -> HttpResponse:
    if not authorized(request):
        return JsonResponse({'detail': 'Authentication required.'}, status=401)
    assert request.user.pk is not None
    scene = get_object_or_404(Scene, pk=scene_id, project__owner=request.user)
    if request.method == 'PATCH':
        try:
            serializer = RevisionInput(data=body(request))
        except ValueError:
            return upload_error('invalid_scene_request', 400)
        if not serializer.is_valid():
            return upload_error('invalid_scene_request', 400)
        data = serializer.validated_data
        try:
            manifest = save_revision(scene_id, request.user.pk, data['base_revision'], data['objects'])
        except Project.DoesNotExist:
            return upload_error('not_found', 404)
        except InvalidSceneObjectError:
            return upload_error('invalid_scene_object', 422)
        except ResourceLimitError as exc:
            return upload_error(str(exc), 429)
        except RevisionConflictError as exc:
            return JsonResponse(
                {
                    'error': {
                        'code': 'revision_conflict',
                        'message': 'The scene revision changed.',
                        'details': {'current_revision': exc.current_revision},
                    }
                },
                status=409,
            )
        return JsonResponse({'manifest': manifest}, headers={'Cache-Control': 'no-store'})
    revision = get_object_or_404(scene.revisions, revision=scene.current_revision)
    try:
        urls = {str(ref.asset_id): signed_asset(ref.asset) for ref in revision.asset_references.select_related('asset')}
    except StorageUnavailableError:
        return upload_error('storage_unavailable', 503)
    return JsonResponse({'manifest': revision.manifest, 'asset_urls': urls}, headers={'Cache-Control': 'no-store'})


def upload_error(code: str, status: int) -> JsonResponse:
    return JsonResponse({'error': {'code': code, 'message': code.replace('_', ' ').capitalize() + '.'}}, status=status)


@require_POST
def uploads(request: HttpRequest) -> HttpResponse:
    if not authorized(request):
        return upload_error('authentication_required', 401)
    try:
        serializer = UploadInput(data=body(request))
    except ValueError:
        return upload_error('invalid_upload_request', 400)
    if not serializer.is_valid():
        return upload_error('invalid_upload_request', 400)
    project_id = serializer.validated_data['project_id']
    media_type, size = serializer.validated_data['media_type'], serializer.validated_data['bytes']
    if media_type not in FORMATS:
        return upload_error('unsupported_media_type', 415)
    if size > MAX_BYTES:
        return upload_error('upload_too_large', 413)
    try:
        session, url = start_upload(request.user, project_id, media_type, size)
    except UploadError as exc:
        return upload_error(exc.code, exc.status)
    except StorageUnavailableError:
        return upload_error('storage_unavailable', 503)
    logger.info('Upload URL issued actor=%s session=%s', request.user.pk, session.pk)
    response = JsonResponse(
        {
            'id': str(session.pk),
            'upload_url': url,
            'required_headers': {'Content-Type': media_type, 'Content-Length': str(size)},
            'expires_at': session.expires_at.isoformat(),
        },
        status=201,
    )
    response['Cache-Control'] = 'no-store'
    return response


@require_POST
def upload_complete(request: HttpRequest, session_id: UUID) -> HttpResponse:
    if not authorized(request):
        return upload_error('authentication_required', 401)
    try:
        asset = complete_upload(request.user, session_id)
    except UploadError as exc:
        return upload_error(exc.code, exc.status)
    except StorageUnavailableError:
        return upload_error('storage_unavailable', 503)
    return JsonResponse({'asset_id': str(asset.pk), 'status': 'verified'})


@require_GET
def asset_download(request: HttpRequest, asset_id: UUID) -> HttpResponse:
    if not authorized(request):
        return upload_error('authentication_required', 401)
    asset = Asset.objects.filter(pk=asset_id, project__owner_id=request.user.pk, source_deleted_at__isnull=True).first()
    if asset is None:
        published = placeable_variants().filter(approved_model_id=asset_id).exists()
        catalog = Asset.objects.filter(pk=asset_id, media_type=GLB_MEDIA_TYPE)
        if not published:
            catalog = catalog.filter(scene_references__revision__scene__project__owner_id=request.user.pk)
        else:
            catalog = catalog.filter(project__isnull=True)
        asset = catalog.first()
    if asset is None:
        return upload_error('not_found', 404)
    try:
        expiry = source_expiration(asset)
        payload = signed_asset(asset) if expiry is None else signed_asset(asset, deadline=expiry)
    except UploadError as exc:
        return upload_error(exc.code, exc.status)
    except StorageUnavailableError:
        return upload_error('storage_unavailable', 503)
    logger.info('Asset download URL issued actor=%s asset=%s', request.user.pk, asset.pk)
    return JsonResponse(payload, headers={'Cache-Control': 'no-store'})


def signed_asset(asset: Asset, *, deadline: datetime | None = None) -> dict[str, str]:
    ttl = settings.UPLOAD_URL_SECONDS
    if not 1 <= ttl <= 3600:
        raise StorageUnavailableError
    now = timezone.now()
    if deadline is not None:
        ttl = min(ttl, int((deadline - now).total_seconds()))
        if ttl < 1:
            raise UploadError('not_found', 404)
    expires_at = now + timedelta(seconds=ttl)
    return {'url': storage().sign('get_object', asset.storage_key, ttl), 'expires_at': expires_at.isoformat()}
