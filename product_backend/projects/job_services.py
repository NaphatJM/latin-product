import hashlib
import json
from collections.abc import Callable
from typing import Any
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from .models import Asset
from .models import Job
from .models import JobStatus
from .models import Project
from .uploads import due_source_photos


class JobStateConflictError(ValueError):
    pass


class JobSourceError(ValueError):
    pass


@transaction.atomic
def submit_job(
    *,
    project_id: UUID,
    owner_id: int,
    request_key: str,
    resolve_profile: Callable[[Asset], dict[str, Any]],
    source_asset_id: UUID | None = None,
    retry_of_id: UUID | None = None,
    admit: Callable[[Project], None] | None = None,
) -> Job:
    """Persist an authorized Mock submission and its initial dispatch together.

    The profile resolver must authorize the fixture and return its pinned
    configuration or raise JobSourceError.
    """
    if not request_key.strip() or (source_asset_id is None) == (retry_of_id is None):
        raise ValueError('Invalid job submission.')
    project = Project.objects.select_for_update(of=('self',)).get(pk=project_id, owner_id=owner_id, owner__is_active=True)
    operation = 'retry' if retry_of_id is not None else 'submit'
    target = retry_of_id if retry_of_id is not None else source_asset_id
    request_hash = hashlib.sha256(json.dumps([operation, str(target)], separators=(',', ':')).encode()).hexdigest()
    existing = project.jobs.filter(request_key=request_key).first()
    if existing is not None:
        if existing.request_hash != request_hash:
            raise JobStateConflictError
        return existing

    original = None
    if retry_of_id is not None:
        original = project.jobs.get(pk=retry_of_id)
        if original.status != JobStatus.FAILED:
            raise JobStateConflictError
        source_asset_id = original.source_asset_id
    assert source_asset_id is not None
    asset = Asset.objects.filter(
        pk=source_asset_id, project=project, source_deleted_at__isnull=True, uploadsession__project=project, uploadsession__owner_id=owner_id
    ).first()
    if asset is None or due_source_photos().filter(pk=asset.pk).exists():
        raise JobSourceError
    configuration = resolve_profile(asset)
    if original is not None and original.configuration != configuration:
        raise JobSourceError
    if admit is not None:
        admit(project)
    job = project.jobs.create(
        source_asset=asset,
        retry_of=original,
        configuration=configuration,
        request_key=request_key,
        request_hash=request_hash,
    )
    job.dispatches.create(dispatch_number=1, available_at=timezone.now())
    return job


@transaction.atomic
def cancel_job(job_id: UUID, owner_id: int) -> tuple[Job, bool]:
    job = Job.objects.select_for_update(of=('self',)).get(
        pk=job_id,
        project__owner_id=owner_id,
        project__owner__is_active=True,
    )
    if job.status == JobStatus.CANCELLED:
        return job, True
    if job.status == JobStatus.CANCELLING:
        return job, False
    if job.status in (JobStatus.RUNNING, JobStatus.VALIDATING):
        job.status = JobStatus.CANCELLING
        job.save(update_fields=['status'])
    elif job.status in (JobStatus.PENDING, JobStatus.QUEUED, JobStatus.WAITING_PROVIDER, JobStatus.RETRYING):
        job.status = JobStatus.CANCELLED
        job.finished_at = timezone.now()
        job.lease_until = None
        job.save(update_fields=['status', 'finished_at', 'lease_until'])
    else:
        raise JobStateConflictError
    return job, False
