import hashlib
from datetime import timedelta
from pathlib import Path
from uuid import UUID

from django.db import connection
from django.db import transaction
from django.utils import timezone

from .glb import GLB_MEDIA_TYPE
from .glb import MAX_GLB_BYTES
from .glb import validate_fixture_glb
from .job_queue import claim_job
from .job_queue import finish_job_cancellation
from .job_queue import renew_job_lease
from .job_services import JobSourceError
from .models import Asset
from .models import Job
from .models import JobStatus
from .models import Project
from .models import Scene
from .scene_saves import create_revision
from .upload_storage import StorageUnavailableError
from .upload_storage import storage
from .uploads import RETENTION


FIXTURE_DIR = Path(__file__).with_name('fixtures') / 'mock_rectangle_v1'
PHOTO_SHA = '9f2c751527651cab64acc07b3fa7d7f7b5e51228c6a54e04423eb54e507f0f90'
SHELL_SHA = '4f3b7097047f144e887510e2684242fb43d6bdde34982314d8b0707870873939'
DEADLINE = timedelta(minutes=5)
LEASE = timedelta(seconds=60)
BACKOFFS = (timedelta(seconds=5), timedelta(seconds=15))
ACTIVE = (JobStatus.PENDING, JobStatus.QUEUED, JobStatus.RUNNING, JobStatus.RETRYING, JobStatus.VALIDATING, JobStatus.CANCELLING)


class MockQuotaError(ValueError):
    pass


def fixture_profile(source: Asset) -> dict[str, str | int]:
    if source.media_type != 'image/png' or source.sha256 != PHOTO_SHA:
        raise JobSourceError
    return {'profile': 'mock_rectangle_v1', 'schema_version': 1, 'photo_sha256': PHOTO_SHA, 'shell_sha256': SHELL_SHA}


def admit_mock_job(project: Project) -> None:
    # Serialize quota reads and new submissions across separate project rows.
    if connection.vendor == 'postgresql':
        with connection.cursor() as cursor:
            cursor.execute('SELECT pg_advisory_xact_lock(%s, %s)', [54217, 1])
    jobs = Job.objects.filter(configuration__profile='mock_rectangle_v1')
    active = jobs.filter(status__in=ACTIVE)
    owner_jobs = jobs.filter(project__owner_id=project.owner_id)
    if (
        active.filter(project=project).exists()
        or active.filter(project__owner_id=project.owner_id).count() >= 2
        or active.count() >= 4
        or owner_jobs.filter(created_at__gte=timezone.now() - timedelta(minutes=1)).count() >= 6
    ):
        raise MockQuotaError


@transaction.atomic
def expire_mock_job(job_id: UUID) -> bool:
    job = Job.objects.select_for_update().filter(pk=job_id, status__in=ACTIVE, created_at__lte=timezone.now() - DEADLINE).first()
    if job is None or job.status == JobStatus.CANCELLING:
        return False
    job.status = JobStatus.FAILED
    job.error_code = 'mock_job_timeout'
    job.finished_at = timezone.now()
    job.lease_until = None
    job.save(update_fields=['status', 'error_code', 'finished_at', 'lease_until'])
    return True


def fenced_job(job_id: UUID, fence: int, status: JobStatus) -> Job | None:
    now = timezone.now()
    return (
        Job.objects.select_for_update(of=('self',))
        .filter(pk=job_id, fence=fence, status=status, lease_until__gt=now, created_at__gt=now - DEADLINE, project__owner__is_active=True)
        .first()
    )


@transaction.atomic
def begin_validation(job_id: UUID, fence: int) -> bool:
    job = fenced_job(job_id, fence, JobStatus.RUNNING)
    if job is None:
        return False
    job.status = JobStatus.VALIDATING
    job.stage_key = 'validate_shell'
    job.save(update_fields=['status', 'stage_key'])
    return True


@transaction.atomic
def fail_validation(job_id: UUID, fence: int) -> None:
    job = fenced_job(job_id, fence, JobStatus.VALIDATING)
    if job is None:
        return
    job.status = JobStatus.FAILED
    job.error_code = 'invalid_mock_shell'
    job.finished_at = timezone.now()
    job.lease_until = None
    job.save(update_fields=['status', 'error_code', 'finished_at', 'lease_until'])


@transaction.atomic
def publish_mock(job_id: UUID, fence: int, data: bytes) -> bool:
    if hashlib.sha256(data).hexdigest() != SHELL_SHA:
        raise ValueError('Mock shell digest changed before publication.')
    project = Project.objects.select_for_update(of=('self',)).get(jobs__pk=job_id)
    job = fenced_job(job_id, fence, JobStatus.VALIDATING)
    if job is None:
        return False
    # The deterministic immutable key lets a replacement worker reuse bytes after a crash.
    key = shell_key(job)
    storage().freeze(key, data, GLB_MEDIA_TYPE)
    if fenced_job(job_id, fence, JobStatus.VALIDATING) is None:
        return False
    asset = Asset.objects.create(
        project=project, storage_key=key, media_type=GLB_MEDIA_TYPE, bytes=len(data), sha256=SHELL_SHA, metadata=job.configuration
    )
    scene = Scene.objects.create(project=project, job=job)
    create_revision(
        scene,
        {
            'schema_version': 1,
            'scene_id': str(scene.pk),
            'revision': 1,
            'units': 'meter',
            'up_axis': 'Y',
            'scale_calibrated': False,
            'room': {'source': 'photo', 'result_kind': 'mock', 'background_asset_id': str(asset.pk)},
            'objects': [],
        },
        None,
    )
    project.current_scene = scene
    project.save(update_fields=['current_scene', 'updated_at'])
    job.status = JobStatus.SUCCEEDED
    job.progress = 100
    job.finished_at = timezone.now()
    job.lease_until = None
    job.save(update_fields=['status', 'progress', 'finished_at', 'lease_until'])
    return True


def shell_key(job: Job) -> str:
    return f'verified/{job.project_id}/mock/{job.pk}/{SHELL_SHA}.glb'


def cleanup_unpublished_shells(limit: int) -> tuple[int, int]:
    candidates = Job.objects.filter(
        status__in=(JobStatus.CANCELLED, JobStatus.FAILED),
        finished_at__lte=timezone.now() - RETENTION,
        configuration__profile='mock_rectangle_v1',
    ).exclude(stages__stage_key='cleanup_shell')
    ids = list(candidates.order_by('finished_at', 'pk').values_list('pk', flat=True)[:limit])
    adapter = storage()
    removed = failed = 0
    for job_id in ids:
        try:
            with transaction.atomic():
                job = candidates.select_for_update(skip_locked=True).filter(pk=job_id).first()
                if job is None:
                    continue
                key = shell_key(job)
                if Asset.objects.filter(storage_key=key).exists():
                    continue
                adapter.delete(key)
                job.stages.create(stage_key='cleanup_shell', attempt=1, compatibility_hash=SHELL_SHA, status='SUCCEEDED', finished_at=timezone.now())
            removed += 1
        except StorageUnavailableError:
            failed += 1
    return removed, failed


def process_mock_job(job_id: UUID) -> None:
    if not Job.objects.filter(pk=job_id, configuration__profile='mock_rectangle_v1').exists():
        return
    if expire_mock_job(job_id):
        return
    fence = claim_job(job_id, LEASE)
    if fence is None:
        return
    try:
        if not begin_validation(job_id, fence):
            return
        job = Job.objects.select_related('source_asset').get(pk=job_id)
        try:
            if job.configuration != fixture_profile(job.source_asset):
                raise ValueError
            with (FIXTURE_DIR / 'shell.glb').open('rb') as shell:
                data = shell.read(MAX_GLB_BYTES + 1)
            if hashlib.sha256(data).hexdigest() != SHELL_SHA:
                raise ValueError
            validate_fixture_glb(data)
        except OSError, ValueError:
            fail_validation(job_id, fence)
            return
        if renew_job_lease(job_id, fence, LEASE):
            publish_mock(job_id, fence, data)
    finally:
        finish_job_cancellation(job_id, fence)
