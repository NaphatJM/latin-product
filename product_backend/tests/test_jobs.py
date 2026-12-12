from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import Mock

import pytest
from django.contrib.auth import get_user_model
from django.db import close_old_connections
from django.db import connection
from django.test import Client
from django.utils import timezone

from projects.job_queue import claim_job
from projects.job_queue import dispatch_job
from projects.job_queue import finish_job_cancellation
from projects.job_queue import recover_expired_run
from projects.job_queue import recover_unclaimed_dispatch
from projects.job_queue import renew_job_lease
from projects.job_services import JobSourceError
from projects.job_services import JobStateConflictError
from projects.job_services import cancel_job
from projects.job_services import submit_job
from projects.models import Asset
from projects.models import Job
from projects.models import JobStatus
from projects.models import Project
from projects.models import UploadSession


@pytest.fixture
def job():
    owner = get_user_model().objects.create_user(username='job-owner')
    project = Project.objects.create(owner=owner, name='Room')
    asset = Asset.objects.create(project=project, storage_key='verified/job-source', media_type='image/png', bytes=1, sha256='a' * 64, metadata={})
    return Job.objects.create(project=project, source_asset=asset, configuration={}, request_key='first', request_hash='b' * 64)


@pytest.mark.django_db
def test_job_status_list_and_cancel_are_owner_scoped(client, job):
    detail = f'/api/v1/jobs/{job.pk}/'
    cancel = f'{detail}cancel/'
    listing = f'/api/v1/projects/{job.project_id}/jobs/'
    assert client.get(detail).status_code == 401
    client.force_login(get_user_model().objects.create_user(username='other-job-owner'))
    assert client.get(detail).status_code == 404
    assert client.get(listing).status_code == 404
    assert client.post(cancel).status_code == 404
    client.force_login(job.project.owner)
    second = Job.objects.create(project=job.project, source_asset=job.source_asset, configuration={}, request_key='second', request_hash='c' * 64)
    first_page = client.get(listing, {'limit': 1}).json()
    assert [item['id'] for item in first_page['items']] == [str(second.pk)]
    second_page = client.get(listing, {'cursor': first_page['next_cursor']}).json()
    assert [item['id'] for item in second_page['items']] == [str(job.pk)]
    assert client.get(listing, {'cursor': 'invalid'}).status_code == 400

    csrf_client = Client(enforce_csrf_checks=True)
    csrf_client.force_login(job.project.owner)
    assert csrf_client.post(cancel).status_code == 403
    assert client.post(cancel).status_code == 202
    assert client.get(detail).json()['status'] == JobStatus.CANCELLED
    assert client.post(cancel).status_code == 200
    job.refresh_from_db()
    assert job.finished_at is not None
    assert job.lease_until is None

    owner = job.project.owner
    owner.is_active = False
    owner.save(update_fields=['is_active'])
    assert client.get(detail).status_code == 401
    assert client.post(cancel).status_code == 401


@pytest.mark.django_db
@pytest.mark.parametrize(
    ('status', 'progress', 'http_status', 'result'),
    [
        (JobStatus.RUNNING, None, 202, JobStatus.CANCELLING),
        (JobStatus.VALIDATING, None, 202, JobStatus.CANCELLING),
        (JobStatus.SUCCEEDED, 100, 409, JobStatus.SUCCEEDED),
        (JobStatus.FAILED, None, 409, JobStatus.FAILED),
    ],
)
def test_cancel_preserves_claimed_and_terminal_semantics(client, job, status, progress, http_status, result):
    job.status = status
    job.progress = progress
    job.save(update_fields=['status', 'progress'])
    client.force_login(job.project.owner)
    assert client.post(f'/api/v1/jobs/{job.pk}/cancel/').status_code == http_status
    job.refresh_from_db()
    assert job.status == result


@pytest.mark.django_db(transaction=True)
def test_send_failure_replays_and_expired_worker_loses_fence(job):
    lease = timedelta(seconds=30)
    first = job.dispatches.create(dispatch_number=1, available_at=timezone.now())
    send = Mock(side_effect=ConnectionError)
    with pytest.raises(ConnectionError):
        dispatch_job(first.pk, send)
    first.refresh_from_db()
    assert first.sent_at is None
    send.side_effect = None
    assert dispatch_job(first.pk, send)
    assert not dispatch_job(first.pk, send)
    assert send.call_count == 2
    fence = claim_job(job.pk, lease)
    assert fence == 1
    assert claim_job(job.pk, lease) is None
    assert renew_job_lease(job.pk, fence, lease)

    Job.objects.filter(pk=job.pk).update(lease_until=timezone.now() - lease)
    assert not renew_job_lease(job.pk, fence, lease)
    assert recover_expired_run(job.pk, timedelta(minutes=5), (timedelta(),))
    second = job.dispatches.get(dispatch_number=2)
    assert dispatch_job(second.pk, send)
    assert claim_job(job.pk, lease) == 2
    assert not renew_job_lease(job.pk, fence, lease)

    Job.objects.filter(pk=job.pk).update(lease_until=timezone.now() - lease)
    assert recover_expired_run(job.pk, timedelta(minutes=5), (timedelta(),))
    job.refresh_from_db()
    assert job.status == JobStatus.FAILED
    assert job.finished_at is not None
    assert job.dispatches.count() == 2


@pytest.mark.django_db(transaction=True)
def test_recover_acknowledged_dispatch_only_after_claim_timeout(job):
    timeout = timedelta(seconds=30)
    deadline = timedelta(minutes=5)
    backoffs = (timedelta(),)
    first = job.dispatches.create(dispatch_number=1, available_at=timezone.now())
    with pytest.raises(ConnectionError):
        dispatch_job(first.pk, Mock(side_effect=ConnectionError))
    assert not recover_unclaimed_dispatch(job.pk, timeout, deadline, backoffs)
    assert dispatch_job(first.pk, Mock())
    assert not recover_unclaimed_dispatch(job.pk, timeout, deadline, backoffs)

    job.dispatches.filter(pk=first.pk).update(sent_at=timezone.now() - timeout)
    assert recover_unclaimed_dispatch(job.pk, timeout, deadline, backoffs)
    assert not recover_unclaimed_dispatch(job.pk, timeout, deadline, backoffs)
    assert claim_job(job.pk, timeout) is None
    second = job.dispatches.get(dispatch_number=2)
    assert dispatch_job(second.pk, Mock())
    job.dispatches.filter(pk=second.pk).update(sent_at=timezone.now() - timeout)
    assert recover_unclaimed_dispatch(job.pk, timeout, deadline, backoffs)
    assert not recover_unclaimed_dispatch(job.pk, timeout, deadline, backoffs)
    job.refresh_from_db()
    assert job.status == JobStatus.FAILED
    assert job.finished_at is not None
    assert job.dispatches.count() == 2


@pytest.mark.django_db(transaction=True)
def test_cancelling_job_requires_current_claim_or_expiry(job):
    lease = timedelta(seconds=30)
    entry = job.dispatches.create(dispatch_number=1, available_at=timezone.now())
    assert dispatch_job(entry.pk, Mock())
    fence = claim_job(job.pk, lease)
    assert fence == 1
    cancel_job(job.pk, job.project.owner_id)
    assert not finish_job_cancellation(job.pk, fence + 1)
    assert not finish_job_cancellation(job.pk)
    assert not renew_job_lease(job.pk, fence, lease)
    Job.objects.filter(pk=job.pk).update(lease_until=timezone.now() - lease)
    assert not finish_job_cancellation(job.pk, fence)
    assert finish_job_cancellation(job.pk)
    job.refresh_from_db()
    assert job.status == JobStatus.CANCELLED
    assert job.finished_at is not None


@pytest.mark.django_db(transaction=True)
def test_concurrent_delivery_claims_job_once(job):
    if connection.vendor != 'postgresql':
        pytest.skip('Requires PostgreSQL row locking.')
    entry = job.dispatches.create(dispatch_number=1, available_at=timezone.now())
    assert dispatch_job(entry.pk, Mock())
    barrier = Barrier(2)

    def claim():
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            return claim_job(job.pk, timedelta(seconds=30))
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        attempts = [pool.submit(claim) for _ in range(2)]
        results = [attempt.result(timeout=15) for attempt in attempts]
    assert results.count(1) == 1
    assert results.count(None) == 1


@pytest.fixture
def verified_source(job):
    source = job.source_asset
    UploadSession.objects.create(
        project=job.project,
        owner=job.project.owner,
        asset=source,
        staging_key='staging/job-source',
        verified_key=source.storage_key,
        expected_bytes=source.bytes,
        claimed_media_type=source.media_type,
        expires_at=timezone.now() + timedelta(minutes=5),
    )
    return source


@pytest.mark.django_db
def test_submit_and_retry_have_separate_idempotency_and_recheck_profile(job, verified_source):
    params = {
        'project_id': job.project_id,
        'owner_id': job.project.owner_id,
        'resolve_profile': Mock(return_value={'fixture': 'test', 'version': 1}),
    }
    submitted = submit_job(**params, source_asset_id=verified_source.pk, request_key='submission')
    assert submitted.dispatches.count() == 1
    assert submit_job(**params, source_asset_id=verified_source.pk, request_key='submission').pk == submitted.pk
    assert params['resolve_profile'].call_count == 1
    with pytest.raises(JobStateConflictError):
        submit_job(**params, retry_of_id=submitted.pk, request_key='submission')
    with pytest.raises(JobStateConflictError):
        submit_job(**params, retry_of_id=submitted.pk, request_key='retry')

    submitted.status = JobStatus.FAILED
    submitted.save(update_fields=['status'])
    params['resolve_profile'].return_value = {'fixture': 'test', 'version': 2}
    with pytest.raises(JobSourceError):
        submit_job(**params, retry_of_id=submitted.pk, request_key='retry')
    params['resolve_profile'].return_value = submitted.configuration
    retry = submit_job(**params, retry_of_id=submitted.pk, request_key='retry')
    assert retry.source_asset_id == verified_source.pk
    assert retry.retry_of_id == submitted.pk
    assert retry.dispatches.count() == 1
    assert submit_job(**params, retry_of_id=submitted.pk, request_key='retry').pk == retry.pk
    submitted.refresh_from_db()
    assert submitted.status == JobStatus.FAILED


@pytest.mark.django_db
def test_submission_rejects_unverified_source(job):
    resolve = Mock(side_effect=JobSourceError)
    params = {'project_id': job.project_id, 'owner_id': job.project.owner_id, 'resolve_profile': resolve}
    with pytest.raises(JobSourceError):
        submit_job(**params, source_asset_id=job.source_asset_id, request_key='unverified')
    resolve.assert_not_called()
    assert not job.project.jobs.filter(request_key='unverified').exists()


@pytest.mark.django_db
def test_submission_rejects_unauthorized_fixture_and_cross_account_request(job, verified_source):
    resolve = Mock(side_effect=JobSourceError)
    other = get_user_model().objects.create_user(username='other-submit-owner')
    params = {'project_id': job.project_id, 'source_asset_id': verified_source.pk, 'resolve_profile': resolve}
    with pytest.raises(Project.DoesNotExist):
        submit_job(**params, owner_id=other.pk, request_key='cross-account')
    resolve.assert_not_called()
    with pytest.raises(JobSourceError):
        submit_job(**params, owner_id=job.project.owner_id, request_key='denied-fixture')
    resolve.assert_called_once()
    assert job.project.jobs.count() == 1


@pytest.mark.django_db(transaction=True)
def test_concurrent_submission_creates_one_job_and_outbox(job, verified_source):
    if connection.vendor != 'postgresql':
        pytest.skip('Requires PostgreSQL row locking.')
    barrier = Barrier(2)
    project_id, owner_id, source_id = job.project_id, job.project.owner_id, verified_source.pk

    def submit():
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            return submit_job(
                project_id=project_id,
                owner_id=owner_id,
                source_asset_id=source_id,
                request_key='concurrent',
                resolve_profile=lambda asset: {'source_digest': asset.sha256},
            ).pk
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        attempts = [pool.submit(submit) for _ in range(2)]
        first, second = (attempt.result(timeout=15) for attempt in attempts)
    assert first == second
    assert Job.objects.get(pk=first).dispatches.count() == 1
