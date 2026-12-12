from collections.abc import Callable
from datetime import timedelta
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from .models import DispatchOutbox
from .models import Job
from .models import JobStatus


def dispatch_job(dispatch_id: int, send: Callable[[UUID], None]) -> bool:
    """Send a due outbox entry. A failed send leaves it available for replay."""
    with transaction.atomic(durable=True):
        entry = DispatchOutbox.objects.filter(pk=dispatch_id, sent_at__isnull=True).first()
        if entry is None:
            return False
        job = Job.objects.select_for_update().get(pk=entry.job_id)
        if (
            job.dispatches.filter(dispatch_number__gt=entry.dispatch_number).exists()
            or job.dispatches.filter(pk=entry.pk, sent_at__isnull=False).exists()
        ):
            return False
        if entry.available_at > timezone.now():
            return False
        if job.status in (JobStatus.PENDING, JobStatus.RETRYING):
            job.status = JobStatus.QUEUED
            job.save(update_fields=['status'])
        elif job.status != JobStatus.QUEUED:
            return False

    # Commit QUEUED before delivery. Concurrent or interrupted sends can repeat.
    send(job.pk)
    DispatchOutbox.objects.filter(pk=dispatch_id, sent_at__isnull=True).update(sent_at=timezone.now())
    return True


@transaction.atomic
def claim_job(job_id: UUID, lease: timedelta) -> int | None:
    if lease <= timedelta():
        raise ValueError('Lease must be positive.')
    job = Job.objects.select_for_update(of=('self',)).filter(pk=job_id, project__owner__is_active=True, status=JobStatus.QUEUED).first()
    if job is None:
        return None
    now = timezone.now()
    job.status = JobStatus.RUNNING
    job.fence += 1
    job.lease_until = now + lease
    if job.started_at is None:
        job.started_at = now
    job.save(update_fields=['status', 'fence', 'lease_until', 'started_at'])
    return job.fence


@transaction.atomic
def renew_job_lease(job_id: UUID, fence: int, lease: timedelta) -> bool:
    if lease <= timedelta():
        raise ValueError('Lease must be positive.')
    job = (
        Job.objects.select_for_update(of=('self',))
        .filter(pk=job_id, fence=fence, project__owner__is_active=True, status__in=(JobStatus.RUNNING, JobStatus.VALIDATING))
        .first()
    )
    now = timezone.now()
    if job is None or job.lease_until is None or job.lease_until <= now:
        return False
    job.lease_until = max(job.lease_until, now + lease)
    job.save(update_fields=['lease_until'])
    return True


@transaction.atomic
def finish_job_cancellation(job_id: UUID, fence: int | None = None) -> bool:
    """Finish on worker acknowledgement, or on reconciliation after lease expiry."""
    job = Job.objects.select_for_update().filter(pk=job_id, status=JobStatus.CANCELLING).first()
    if job is None:
        return False
    now = timezone.now()
    lease_active = job.lease_until is not None and job.lease_until > now
    if lease_active and (fence is None or job.fence != fence):
        return False
    if not lease_active and fence is not None:
        return False
    job.status = JobStatus.CANCELLED
    job.lease_until = None
    job.finished_at = now
    job.save(update_fields=['status', 'lease_until', 'finished_at'])
    return True


@transaction.atomic
def recover_unclaimed_dispatch(job_id: UUID, claim_timeout: timedelta, deadline: timedelta, backoffs: tuple[timedelta, ...]) -> bool:
    """Replace an acknowledged but unclaimed dispatch within caller-supplied limits."""
    if claim_timeout <= timedelta() or deadline <= timedelta() or any(delay < timedelta() for delay in backoffs):
        raise ValueError('Invalid recovery limits.')
    job = Job.objects.select_for_update().filter(pk=job_id, status=JobStatus.QUEUED).first()
    if job is None:
        return False
    dispatch = job.dispatches.order_by('-dispatch_number').first()
    now = timezone.now()
    if dispatch is None or dispatch.sent_at is None or dispatch.sent_at + claim_timeout > now:
        return False
    reschedule_or_fail(job, dispatch.dispatch_number, deadline, backoffs)
    return True


@transaction.atomic
def recover_expired_run(job_id: UUID, deadline: timedelta, backoffs: tuple[timedelta, ...]) -> bool:
    """Reschedule a lost running job within caller-supplied execution limits."""
    if deadline <= timedelta() or any(delay < timedelta() for delay in backoffs):
        raise ValueError('Invalid recovery limits.')
    job = Job.objects.select_for_update().filter(pk=job_id, status__in=(JobStatus.RUNNING, JobStatus.VALIDATING)).first()
    now = timezone.now()
    if job is None or job.lease_until is None or job.lease_until > now:
        return False
    dispatch = job.dispatches.order_by('-dispatch_number').first()
    if dispatch is None:
        raise ValueError('A claimed job must have a dispatch record.')
    reschedule_or_fail(job, dispatch.dispatch_number, deadline, backoffs)
    return True


def reschedule_or_fail(job: Job, dispatch_number: int, deadline: timedelta, backoffs: tuple[timedelta, ...]) -> None:
    now = timezone.now()
    retry_index = dispatch_number - 1
    job.lease_until = None
    if 0 <= retry_index < len(backoffs) and now + backoffs[retry_index] < job.created_at + deadline:
        job.status = JobStatus.RETRYING
        job.dispatches.create(dispatch_number=dispatch_number + 1, available_at=now + backoffs[retry_index])
    else:
        job.status = JobStatus.FAILED
        job.error_code = 'worker_recovery_exhausted'
        job.finished_at = now
    job.save(update_fields=['status', 'lease_until', 'finished_at', 'error_code'])
