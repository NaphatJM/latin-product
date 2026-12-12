from datetime import timedelta
from io import BytesIO
from os import environ
from time import monotonic
from time import sleep
from unittest.mock import Mock
from urllib.parse import urlsplit
from uuid import uuid4

import pytest
from celery.contrib.testing.worker import start_worker
from django.contrib.auth import get_user_model
from django.test import Client
from django.test import override_settings
from django.utils import timezone
from PIL import Image

from product_backend.celery import app
from projects.job_queue import claim_job
from projects.job_queue import dispatch_job
from projects.job_queue import recover_expired_run
from projects.mock_photo import BACKOFFS
from projects.mock_photo import DEADLINE
from projects.mock_photo import FIXTURE_DIR
from projects.mock_photo import LEASE
from projects.mock_photo import begin_validation
from projects.mock_photo import cleanup_unpublished_shells
from projects.mock_photo import process_mock_job
from projects.mock_photo import publish_mock
from projects.mock_photo import shell_key
from projects.models import Asset
from projects.models import Job
from projects.models import JobStatus
from projects.models import Project
from projects.tasks import run_mock_photo
from projects.upload_storage import ObjectMissingError
from projects.upload_storage import StorageUnavailableError
from projects.upload_storage import storage
from projects.uploads import cleanup_source_photos


@pytest.fixture
def mock_project(client):
    owner = get_user_model().objects.create_user(username='mock-owner')
    client.force_login(owner)
    return Project.objects.create(owner=owner, name='Mock room')


@pytest.fixture
def private_objects(monkeypatch):
    objects = {}

    def read(key, limit):
        if key not in objects:
            raise ObjectMissingError
        return objects[key][:limit]

    def freeze(key, data, media_type):
        assert objects.setdefault(key, data) == data

    adapter = Mock(read=read, freeze=freeze, sign=Mock(return_value='https://example.com/signed-artifact'), delete=lambda key: objects.pop(key, None))
    for module in ('uploads', 'mock_photo', 'views'):
        monkeypatch.setattr(f'projects.{module}.storage', lambda: adapter)
    return objects


def upload(client, project, private_objects, data):
    response = client.post(
        '/api/v1/uploads/', {'project_id': str(project.pk), 'media_type': 'image/png', 'bytes': len(data)}, content_type='application/json'
    )
    assert response.status_code == 201
    session_id = response.json()['id']
    private_objects[f'staging/{project.pk}/{session_id}'] = data
    completed = client.post(f'/api/v1/uploads/{session_id}/complete/')
    assert completed.status_code == 200
    return completed.json()['asset_id']


@pytest.mark.django_db(transaction=True)
@override_settings(MOCK_PHOTO_ENABLED=True)
def test_mock_reference_to_openable_scene_with_worker_loss(client, mock_project, private_objects):
    reference = client.get('/api/v1/mock-photo/reference/')
    reference_bytes = b''.join(reference.streaming_content)
    reference.close()
    source_id = upload(client, mock_project, private_objects, reference_bytes)
    url = f'/api/v1/projects/{mock_project.pk}/jobs/'
    params = {'source_asset_id': source_id}
    first = client.post(url, params, content_type='application/json', headers={'Idempotency-Key': 'demo'})
    assert first.status_code == 202
    repeat = client.post(url, params, content_type='application/json', headers={'Idempotency-Key': 'demo'})
    assert repeat.json()['id'] == first.json()['id']
    assert client.post(url, params, content_type='application/json', headers={'Idempotency-Key': 'other'}).status_code == 429
    job = Job.objects.get(pk=first.json()['id'])
    assert dispatch_job(job.dispatches.get().pk, Mock())
    stale_fence = claim_job(job.pk, LEASE)
    assert begin_validation(job.pk, stale_fence)
    Job.objects.filter(pk=job.pk).update(lease_until=timezone.now() - timedelta(seconds=1))
    assert recover_expired_run(job.pk, DEADLINE, BACKOFFS)
    retry = job.dispatches.get(dispatch_number=2)
    job.dispatches.filter(pk=retry.pk).update(available_at=timezone.now())
    assert dispatch_job(retry.pk, process_mock_job)
    assert not publish_mock(job.pk, stale_fence, (FIXTURE_DIR / 'shell.glb').read_bytes())
    process_mock_job(job.pk)
    published = client.get(first.headers['Location']).json()
    assert published['status'] == JobStatus.SUCCEEDED
    scene = client.get(f'/api/v1/scenes/{published["scene_id"]}/').json()
    assert scene['manifest']['room']['result_kind'] == 'mock'
    assert scene['manifest']['scale_calibrated'] is False
    assert scene['manifest']['objects'] == []
    assert list(scene['asset_urls']) == [scene['manifest']['room']['background_asset_id']]
    assert mock_project.scenes.count() == 1


@pytest.mark.django_db(transaction=True)
@override_settings(MOCK_PHOTO_ENABLED=True)
def test_unapproved_photo_and_invalid_shell_do_not_replace_manual_scene(client, mock_project, private_objects, monkeypatch, tmp_path):
    manual = client.post(
        f'/api/v1/projects/{mock_project.pk}/manual-scene/',
        {'shape': 'rectangle', 'width': 4, 'length': 5, 'height': 3},
        content_type='application/json',
    ).json()
    other = BytesIO()
    Image.new('RGB', (10, 10)).save(other, format='PNG')
    rejected = upload(client, mock_project, private_objects, other.getvalue())
    url = f'/api/v1/projects/{mock_project.pk}/jobs/'
    headers = {'Idempotency-Key': 'demo'}
    assert client.post(url, {'source_asset_id': rejected}, headers=headers, content_type='application/json').status_code == 422
    source = upload(client, mock_project, private_objects, (FIXTURE_DIR / 'reference.png').read_bytes())
    submission = client.post(url, {'source_asset_id': source}, headers=headers, content_type='application/json')
    job = Job.objects.get(pk=submission.json()['id'])
    (tmp_path / 'shell.glb').write_bytes(b'broken')
    monkeypatch.setattr('projects.mock_photo.FIXTURE_DIR', tmp_path)
    assert dispatch_job(job.dispatches.get().pk, process_mock_job)
    assert client.get(submission.headers['Location']).json()['error']['code'] == 'invalid_mock_shell'
    mock_project.refresh_from_db()
    assert str(mock_project.current_scene_id) == manual['scene_id']
    retry = client.generic('POST', f'/api/v1/jobs/{job.pk}/retry/', headers={'Idempotency-Key': 'recover'})
    assert retry.status_code == 202
    assert retry.json()['retry_of_id'] == str(job.pk)


@pytest.mark.django_db
@override_settings(MOCK_PHOTO_ENABLED=True)
def test_cleanup_expires_terminal_photo_without_deleting_job_history(client, mock_project, private_objects, monkeypatch):
    source = upload(client, mock_project, private_objects, (FIXTURE_DIR / 'reference.png').read_bytes())
    url = f'/api/v1/projects/{mock_project.pk}/jobs/'
    submission = client.post(url, {'source_asset_id': source}, headers={'Idempotency-Key': 'old'}, content_type='application/json')
    assert submission.status_code == 202
    job = Job.objects.get(pk=submission.json()['id'])
    assert cleanup_source_photos(10) == (0, 0)
    Job.objects.filter(pk=job.pk).update(status=JobStatus.FAILED, finished_at=timezone.now() - timedelta(days=8))
    with monkeypatch.context() as patch:
        patch.setattr('projects.uploads.storage', lambda: Mock(delete=Mock(side_effect=StorageUnavailableError)))
        assert cleanup_source_photos(10) == (0, 1)
    assert cleanup_source_photos(10) == (1, 0)
    assert cleanup_source_photos(10) == (0, 0)
    assert job.source_asset.storage_key not in private_objects
    assert client.get(f'/api/v1/assets/{source}/download/').status_code == 404
    assert client.get(submission.headers['Location']).json()['status'] == JobStatus.FAILED
    private_objects[shell_key(job)] = (FIXTURE_DIR / 'shell.glb').read_bytes()
    assert cleanup_unpublished_shells(10) == (1, 0)
    assert cleanup_unpublished_shells(10) == (0, 0)
    assert shell_key(job) not in private_objects


@pytest.mark.django_db
@override_settings(MOCK_PHOTO_ENABLED=True)
def test_abandoned_photo_access_expires_before_cleanup(client, mock_project, private_objects):
    source = upload(client, mock_project, private_objects, (FIXTURE_DIR / 'reference.png').read_bytes())
    asset = Asset.objects.get(pk=source)
    Asset.objects.filter(pk=source).update(created_at=timezone.now() - timedelta(hours=25))
    assert client.get(f'/api/v1/assets/{source}/download/').status_code == 404
    assert (
        client.post(
            f'/api/v1/projects/{mock_project.pk}/jobs/',
            {'source_asset_id': source},
            content_type='application/json',
            headers={'Idempotency-Key': 'expired'},
        ).status_code
        == 422
    )
    assert asset.storage_key in private_objects
    assert cleanup_source_photos(10) == (1, 0)
    assert asset.storage_key not in private_objects


@pytest.mark.django_db
def test_invalid_upload_completion_reuses_terminal_validation(client, mock_project, private_objects, monkeypatch):
    image = b'invalid PNG'
    response = client.post(
        '/api/v1/uploads/',
        {'project_id': str(mock_project.pk), 'media_type': 'image/png', 'bytes': len(image)},
        content_type='application/json',
    )
    session_id = response.json()['id']
    private_objects[f'staging/{mock_project.pk}/{session_id}'] = image
    route = f'/api/v1/uploads/{session_id}/complete/'
    first = client.post(route)
    assert first.status_code == 422
    storage = Mock(side_effect=AssertionError('Storage should be skipped for a completed validation.'))
    monkeypatch.setattr('projects.uploads.storage', storage)
    repeat = client.post(route)
    assert repeat.status_code == 422 and repeat.json() == first.json()
    storage.assert_not_called()


@pytest.mark.django_db(transaction=True)
@override_settings(MOCK_PHOTO_ENABLED=True)
def test_share_uses_revocable_guest_shell_url_without_private_ids(client, mock_project, private_objects, monkeypatch):
    source = upload(client, mock_project, private_objects, (FIXTURE_DIR / 'reference.png').read_bytes())
    response = client.post(
        f'/api/v1/projects/{mock_project.pk}/jobs/',
        {'source_asset_id': source},
        content_type='application/json',
        headers={'Idempotency-Key': 'shared'},
    )
    job = Job.objects.get(pk=response.json()['id'])
    assert dispatch_job(job.dispatches.get().pk, process_mock_job)
    publication = client.post(
        f'/api/v1/scenes/{job.scene.pk}/shares/',
        {'revision': 1, 'kind': 'layout'},
        content_type='application/json',
    )
    url = f'/api/v1/shares/{publication.json()["token"]}/'
    guest = Client()
    projected = guest.get(url).json()
    grant = next(iter(projected['asset_urls'].values()))['url']
    assert not any(str(identifier) in grant for identifier in (mock_project.pk, job.pk))
    route = urlsplit(grant)
    monkeypatch.setattr('projects.share_views.storage', lambda: Mock(read=lambda key, limit: private_objects[key][:limit]))
    assert guest.get(route.path).status_code == 404
    assert guest.get(f'{route.path}?{route.query}').content == (FIXTURE_DIR / 'shell.glb').read_bytes()
    with monkeypatch.context() as patch:
        patch.setattr('projects.share_views.time', lambda: 9_000_000_000)
        assert guest.get(f'{route.path}?{route.query}').status_code == 404
    assert client.delete(url).status_code == 204
    assert guest.get(f'{route.path}?{route.query}').status_code == 404


@pytest.mark.django_db(transaction=True)
@pytest.mark.skipif(environ.get('TASK04_TEST_S3') != '1', reason='Needs Compose Redis and MinIO')
@override_settings(MOCK_PHOTO_ENABLED=True)
def test_redis_worker_publishes_private_shell_to_minio(client, mock_project):
    adapter = storage()
    reference = (FIXTURE_DIR / 'reference.png').read_bytes()
    response = client.post(
        '/api/v1/uploads/', {'project_id': str(mock_project.pk), 'media_type': 'image/png', 'bytes': len(reference)}, content_type='application/json'
    )
    session_id = response.json()['id']
    staging = f'staging/{mock_project.pk}/{session_id}'
    verified = f'verified/{mock_project.pk}/{session_id}'
    adapter.freeze(staging, reference, 'image/png')
    blob_key = None
    try:
        source = client.post(f'/api/v1/uploads/{session_id}/complete/').json()['asset_id']
        result = client.post(
            f'/api/v1/projects/{mock_project.pk}/jobs/',
            {'source_asset_id': source},
            content_type='application/json',
            headers={'Idempotency-Key': 'compose-round-trip'},
        )
        assert result.status_code == 202
        job = Job.objects.get(pk=result.json()['id'])
        queue = f'mock-photo-test-{uuid4().hex}'
        with start_worker(app, perform_ping_check=False, queues=[queue]):
            assert dispatch_job(job.dispatches.get().pk, lambda job_id: run_mock_photo.apply_async(args=[str(job_id)], queue=queue))
            deadline = monotonic() + 12
            while monotonic() < deadline:
                job.refresh_from_db()
                if job.status in (JobStatus.SUCCEEDED, JobStatus.FAILED):
                    break
                sleep(0.1)
        assert job.status == JobStatus.SUCCEEDED
        blob_key = job.scene.revisions.get().asset_references.get().asset.storage_key
        assert adapter.read(blob_key, 4096) == (FIXTURE_DIR / 'shell.glb').read_bytes()
        assert client.get(f'/api/v1/scenes/{job.scene.pk}/').status_code == 200
    finally:
        for key in (staging, verified, blob_key):
            if key:
                adapter.delete(key)
