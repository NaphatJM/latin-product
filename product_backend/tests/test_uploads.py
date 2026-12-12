import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import BytesIO
from threading import Barrier

import pytest
import requests
from django.contrib.auth import get_user_model
from django.db import close_old_connections
from django.test import Client
from django.utils import timezone
from PIL import Image

from projects.models import Asset
from projects.models import Project
from projects.models import UploadSession
from projects.upload_storage import ObjectMissingError
from projects.upload_storage import StorageUnavailableError
from projects.upload_storage import UploadStorage
from projects.upload_storage import storage
from projects.uploads import UploadError
from projects.uploads import cleanup_uploads
from projects.uploads import start_upload
from projects.uploads import validate_image


def image_bytes(image_format='PNG', size=(40, 30)):
    output = BytesIO()
    Image.new('RGB', size).save(output, image_format)
    return output.getvalue()


@pytest.mark.parametrize('image_format, media_type', [('JPEG', 'image/jpeg'), ('PNG', 'image/png'), ('WEBP', 'image/webp')])
def test_decoder_accepts_supported_formats(image_format, media_type):
    assert validate_image(image_bytes(image_format), media_type) == {'width': 40, 'height': 30}


def test_decoder_rejects_forged_truncated_and_oversized_images():
    for image in (image_bytes('JPEG'), image_bytes()[:50], b'broken'):
        with pytest.raises(UploadError, match='invalid_media'):
            validate_image(image, 'image/png')
    with pytest.raises(UploadError, match='image_dimensions_exceeded'):
        validate_image(image_bytes(size=(8193, 1)), 'image/png')


@pytest.mark.django_db
def test_upload_limits_apply_across_projects(monkeypatch, settings):
    settings.UPLOAD_STORAGE = ('test', 'http://test', 'http://test')
    monkeypatch.setattr(UploadStorage, 'sign', lambda *args, **kwargs: 'https://storage.invalid/upload')
    owner = get_user_model().objects.create_user(username='rate-owner')
    first = Project.objects.create(owner=owner, name='First')
    second = Project.objects.create(owner=owner, name='Second')
    for _ in range(2):
        for _ in range(10):
            start_upload(owner, first.pk, 'image/png', 100)
        with pytest.raises(UploadError, match='upload_limit'):
            start_upload(owner, second.pk, 'image/png', 100)
        UploadSession.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    with pytest.raises(UploadError, match='upload_limit'):
        start_upload(owner, second.pk, 'image/png', 100)


@pytest.mark.skipif(os.getenv('TASK04_TEST_S3') != '1', reason='Requires private MinIO')
@pytest.mark.django_db(transaction=True)
def test_private_upload_lifecycle(monkeypatch):
    owner = get_user_model().objects.create_user(username='upload-owner')
    other = get_user_model().objects.create_user(username='upload-other')
    project = Project.objects.create(owner=owner, name='Room')
    client = Client()
    client.force_login(owner)
    stranger = Client()
    stranger.force_login(other)
    data = image_bytes()
    payload = {'project_id': str(project.pk), 'media_type': 'image/png', 'bytes': len(data)}
    create = '/api/v1/uploads/'
    adapter = storage()
    assert stranger.post(create, payload, content_type='application/json').status_code == 404
    assert not UploadSession.objects.exists()
    assert client.post(create, {**payload, 'bytes': 10485761}, content_type='application/json').status_code == 413
    csrf_client = Client(enforce_csrf_checks=True)
    csrf_client.force_login(owner)
    assert csrf_client.post(create, payload, content_type='application/json').status_code == 403
    try:
        invalid = client.post(create, payload, content_type='application/json').json()
        assert requests.put(invalid['upload_url'], data=b'x' * len(data), headers=invalid['required_headers'], timeout=10).ok
        assert client.post(f'/api/v1/uploads/{invalid["id"]}/complete/').status_code == 422
        UploadSession.objects.filter(pk=invalid['id']).update(expires_at=timezone.now() - timedelta(seconds=1))
        assert client.post(f'/api/v1/uploads/{invalid["id"]}/complete/').status_code == 409
        assert not Asset.objects.exists()
        with monkeypatch.context() as patch:
            signed_at = timezone.now() - timedelta(minutes=10)
            patch.setattr('botocore.auth.get_current_datetime', lambda: signed_at)
            expired_url = adapter.sign(
                'put_object',
                'staging/expired-test',
                300,
                ContentType='image/png',
                ContentLength=len(data),
            )
        assert requests.put(expired_url, data=data, headers=invalid['required_headers'], timeout=10).status_code == 403

        issued = client.post(create, payload, content_type='application/json')
        assert issued.status_code == 201
        upload = issued.json()
        url = f'/api/v1/uploads/{upload["id"]}/complete/'
        assert stranger.post(url).status_code == 404
        assert client.post(url).status_code == 409
        assert requests.put(upload['upload_url'], data=data + b'x', headers=upload['required_headers'], timeout=10).status_code == 403
        assert requests.put(upload['upload_url'], data=data, headers=upload['required_headers'], timeout=10).ok
        barrier = Barrier(2)

        def complete():
            close_old_connections()
            try:
                concurrent_client = Client()
                concurrent_client.force_login(get_user_model().objects.get(pk=owner.pk))
                barrier.wait(timeout=10)
                return concurrent_client.post(url)
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            first, second = (future.result() for future in (pool.submit(complete), pool.submit(complete)))
        assert first.status_code == second.status_code == 200
        assert first.json() == second.json() == client.post(url).json()
        asset = Asset.objects.get()
        assert asset.sha256 == hashlib.sha256(data).hexdigest()
        assert requests.put(upload['upload_url'], data=b'x' * len(data), headers=upload['required_headers'], timeout=10).ok
        download = f'/api/v1/assets/{asset.pk}/download/'
        assert stranger.get(download).status_code == 404
        download_url = client.get(download).json()['url']
        assert requests.get(download_url, timeout=10).content == data
        assert requests.get(download_url.split('?')[0], timeout=10).status_code == 403

        old = timezone.now() - timedelta(hours=25)
        orphan = UploadSession.objects.get(pk=invalid['id'])
        adapter.freeze(orphan.verified_key, data, 'image/png')
        UploadSession.objects.update(created_at=old, expires_at=old)
        with monkeypatch.context() as patch:

            def fail_delete(self, key):
                raise StorageUnavailableError

            patch.setattr(UploadStorage, 'delete', fail_delete)
            assert cleanup_uploads(100) == (0, 2)
            assert UploadSession.objects.filter(cleaned_at__isnull=True).count() == 2
        assert cleanup_uploads(100) == (2, 0)
        assert cleanup_uploads(100) == (0, 0)
        assert adapter.read(asset.storage_key, len(data)) == data
        with pytest.raises(ObjectMissingError):
            adapter.read(orphan.verified_key, 1)
        for key in UploadSession.objects.values_list('staging_key', flat=True):
            with pytest.raises(ObjectMissingError):
                adapter.read(key, 1)
    finally:
        for staging_key, verified_key in UploadSession.objects.values_list('staging_key', 'verified_key'):
            adapter.delete(staging_key)
            adapter.delete(verified_key)
