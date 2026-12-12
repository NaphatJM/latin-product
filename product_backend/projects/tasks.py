import logging
from uuid import UUID

from celery import shared_task
from django.conf import settings
from django.utils import timezone
from kombu.exceptions import OperationalError

from .job_queue import dispatch_job
from .job_queue import finish_job_cancellation
from .job_queue import recover_expired_run
from .job_queue import recover_unclaimed_dispatch
from .mock_photo import ACTIVE
from .mock_photo import BACKOFFS
from .mock_photo import DEADLINE
from .mock_photo import LEASE
from .mock_photo import cleanup_unpublished_shells
from .mock_photo import expire_mock_job
from .mock_photo import process_mock_job
from .models import DispatchOutbox
from .models import Job
from .models import JobStatus
from .uploads import cleanup_source_photos
from .uploads import cleanup_uploads


logger = logging.getLogger(__name__)


@shared_task(ignore_result=True, acks_late=True)
def run_mock_photo(job_id: str) -> None:
    process_mock_job(UUID(job_id))


def send_mock_photo(job_id: UUID) -> None:
    run_mock_photo.delay(str(job_id))


@shared_task(ignore_result=True, soft_time_limit=210, time_limit=240)
def reconcile_media() -> None:
    _, staging_failed = cleanup_uploads(25)
    _, source_failed = cleanup_source_photos(25)
    _, mock_failed = cleanup_unpublished_shells(25)
    if staging_failed or source_failed or mock_failed:
        logger.warning('Media cleanup will retry staging_failures=%s source_failures=%s mock_failures=%s', staging_failed, source_failed, mock_failed)


@shared_task(ignore_result=True)
def reconcile_mock_photo() -> None:
    now = timezone.now()
    active = Job.objects.filter(configuration__profile='mock_rectangle_v1', status__in=ACTIVE)
    for job in active.iterator():
        if job.status == JobStatus.CANCELLING:
            finish_job_cancellation(job.pk)
        elif not expire_mock_job(job.pk):
            if job.status in (JobStatus.RUNNING, JobStatus.VALIDATING):
                recover_expired_run(job.pk, DEADLINE, BACKOFFS)
            elif job.status == JobStatus.QUEUED:
                recover_unclaimed_dispatch(job.pk, LEASE, DEADLINE, BACKOFFS)
    if not settings.MOCK_PHOTO_ENABLED:
        return
    due = DispatchOutbox.objects.filter(
        job__configuration__profile='mock_rectangle_v1',
        job__status__in=(JobStatus.PENDING, JobStatus.RETRYING, JobStatus.QUEUED),
        sent_at__isnull=True,
        available_at__lte=now,
    ).order_by('available_at', 'id')
    for dispatch_id in due.values_list('pk', flat=True)[:32]:
        try:
            dispatch_job(dispatch_id, send_mock_photo)
        except OperationalError:
            logger.warning('Mock Photo broker send failed outbox_id=%s', dispatch_id)
            break
