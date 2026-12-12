from datetime import UTC
from uuid import UUID

from django.conf import settings
from django.core import signing
from django.db.models import Q
from django.http import FileResponse
from django.http import HttpRequest
from django.http import JsonResponse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_GET
from django.views.decorators.http import require_http_methods
from django.views.decorators.http import require_POST
from rest_framework import serializers

from .job_services import JobSourceError
from .job_services import JobStateConflictError
from .job_services import cancel_job
from .job_services import submit_job
from .mock_photo import FIXTURE_DIR
from .mock_photo import MockQuotaError
from .mock_photo import admit_mock_job
from .mock_photo import fixture_profile
from .models import Job
from .models import JobStatus
from .models import Project
from .views import authorized
from .views import body


def job_error(code: str, message: str, status: int) -> JsonResponse:
    return JsonResponse({'error': {'code': code, 'message': message}}, status=status)


def job_json(job: Job) -> dict:
    created_at = job.created_at
    if timezone.is_naive(created_at):
        created_at = timezone.make_aware(created_at, timezone.get_default_timezone())
    scene_id = None
    if job.status == JobStatus.SUCCEEDED:
        scene = getattr(job, 'scene', None)
        if scene is not None and scene.project_id == job.project_id:
            scene_id = str(scene.pk)
    return {
        'id': str(job.pk),
        'project_id': str(job.project_id),
        'status': job.status,
        'stage_key': job.stage_key,
        'progress': job.progress,
        'scene_id': scene_id,
        'retry_of_id': str(job.retry_of_id) if job.retry_of_id else None,
        'created_at': created_at.astimezone(UTC).isoformat().replace('+00:00', 'Z'),
        'error': {'code': job.error_code, 'message': 'Job processing failed.'} if job.error_code else None,
    }


@require_GET
def job_detail(request: HttpRequest, job_id: UUID) -> JsonResponse:
    if not authorized(request):
        return job_error('authentication_required', 'Authentication required.', 401)
    job = Job.objects.select_related('scene').filter(pk=job_id, project__owner_id=request.user.pk).first()
    if job is None:
        return job_error('not_found', 'Job not found.', 404)
    return JsonResponse(job_json(job))


@require_http_methods(['GET', 'POST'])
def project_jobs(request: HttpRequest, project_id: UUID) -> JsonResponse:
    if not authorized(request):
        return job_error('authentication_required', 'Authentication required.', 401)
    project = Project.objects.filter(pk=project_id, owner_id=request.user.pk).first()
    if project is None:
        return job_error('not_found', 'Project not found.', 404)
    if request.method == 'POST':
        return mock_submission(request, project_id)
    salt = f'project-jobs:{project_id}'
    query = project.jobs.select_related('scene').order_by('-created_at', '-id')
    try:
        limit = min(max(int(request.GET.get('limit', '20')), 1), 100)
        cursor = request.GET.get('cursor')
        if cursor:
            value = signing.loads(cursor, salt=salt)
            if not isinstance(value, list) or len(value) != 2 or not all(isinstance(item, str) for item in value):
                raise ValueError
            timestamp, last_id = parse_datetime(value[0]), UUID(value[1])
            if timestamp is None or timezone.is_aware(timestamp) != settings.USE_TZ:
                raise ValueError
            query = query.filter(Q(created_at__lt=timestamp) | Q(created_at=timestamp, id__lt=last_id))
        rows = list(query[: limit + 1])
    except ValueError, signing.BadSignature:
        return job_error('invalid_pagination', 'Invalid pagination.', 400)
    next_cursor = None
    if len(rows) > limit:
        last_job = rows[limit - 1]
        next_cursor = signing.dumps([last_job.created_at.isoformat(), str(last_job.pk)], salt=salt)
    return JsonResponse({'items': [job_json(job) for job in rows[:limit]], 'next_cursor': next_cursor})


class MockSubmissionInput(serializers.Serializer):
    source_asset_id = serializers.UUIDField()


def mock_submission(request: HttpRequest, project_id: UUID, retry_of_id: UUID | None = None) -> JsonResponse:
    if not settings.MOCK_PHOTO_ENABLED:
        return job_error('mock_photo_unavailable', 'Mock Photo is paused.', 503)
    request_key = request.headers.get('Idempotency-Key', '')
    if not 1 <= len(request_key) <= 128 or not request_key.isascii() or not request_key.isprintable() or request_key != request_key.strip():
        return job_error('invalid_idempotency_key', 'Provide an Idempotency-Key of up to 128 characters.', 400)
    try:
        data = body(request) if request.body else {}
    except ValueError:
        return job_error('invalid_job_request', 'Invalid job request.', 400)
    source_asset_id = None
    if retry_of_id is None:
        serializer = MockSubmissionInput(data=data)
        if set(data) != {'source_asset_id'} or not serializer.is_valid():
            return job_error('invalid_job_request', 'Provide a verified source asset ID.', 400)
        source_asset_id = serializer.validated_data['source_asset_id']
    elif data:
        return job_error('invalid_job_request', 'Retry uses the original fixture.', 400)
    assert request.user.pk is not None
    try:
        job = submit_job(
            project_id=project_id,
            owner_id=request.user.pk,
            request_key=request_key,
            resolve_profile=fixture_profile,
            retry_of_id=retry_of_id,
            source_asset_id=source_asset_id,
            admit=admit_mock_job,
        )
    except Project.DoesNotExist, Job.DoesNotExist:
        return job_error('not_found', 'Job or project not found.', 404)
    except JobSourceError:
        return job_error('fixture_not_approved', 'Use the approved Mock Photo fixture.', 422)
    except JobStateConflictError:
        return job_error('job_state_conflict', 'This request conflicts with an existing job.', 409)
    except MockQuotaError:
        return job_error('mock_quota_exceeded', 'Job capacity reached. Try again later.', 429)
    response = JsonResponse(job_json(job), status=202)
    response['Location'] = f'/api/v1/jobs/{job.pk}/'
    return response


@require_POST
def job_retry(request: HttpRequest, job_id: UUID) -> JsonResponse:
    if not authorized(request):
        return job_error('authentication_required', 'Authentication required.', 401)
    job = Job.objects.filter(pk=job_id, project__owner_id=request.user.pk).first()
    if job is None:
        return job_error('not_found', 'Job not found.', 404)
    return mock_submission(request, job.project_id, job_id)


@require_GET
def mock_reference(request: HttpRequest) -> FileResponse | JsonResponse:
    if not authorized(request):
        return job_error('authentication_required', 'Authentication required.', 401)
    if not settings.MOCK_PHOTO_ENABLED:
        return job_error('mock_photo_unavailable', 'Mock Photo is paused.', 503)
    return FileResponse((FIXTURE_DIR / 'reference.png').open('rb'), content_type='image/png')


@require_POST
def job_cancel(request: HttpRequest, job_id: UUID) -> JsonResponse:
    if not authorized(request):
        return job_error('authentication_required', 'Authentication required.', 401)
    assert request.user.pk is not None
    try:
        job, already_cancelled = cancel_job(job_id, request.user.pk)
    except Job.DoesNotExist:
        return job_error('not_found', 'Job not found.', 404)
    except JobStateConflictError:
        return job_error('job_state_conflict', 'This job cannot be cancelled.', 409)
    return JsonResponse(job_json(job), status=200 if already_cancelled else 202)
