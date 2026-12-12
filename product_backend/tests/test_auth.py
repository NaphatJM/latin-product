from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import Mock
from unittest.mock import patch
from urllib.parse import parse_qs
from urllib.parse import urlparse

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.db import close_old_connections
from django.db import connection
from django.test import Client
from django.test import override_settings
from django.utils import timezone

from users.models import ExternalIdentity


@pytest.fixture(autouse=True)
def allow_rate_limit():
    with patch('users.views.check_limit', return_value=0):
        yield


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID='client', GOOGLE_CLIENT_SECRET='secret', GOOGLE_REDIRECT_URI='https://example.com/callback')
def test_google_login_replay_and_deactivation():
    client = Client()
    start = client.get('/api/v1/auth/google/start/')
    params = parse_qs(urlparse(start.url).query)
    claims = {'iss': 'accounts.google.com', 'sub': 'subject', 'nonce': params['nonce'][0]}
    with patch('users.views.requests.post') as exchange, patch('users.views.id_token.verify_oauth2_token', return_value=claims):
        exchange.return_value.json.return_value = {'id_token': 'token'}
        callback = '/api/v1/auth/google/callback/'
        response = client.get(callback, {'state': params['state'][0], 'code': 'code'})
        assert response.status_code == 302
        cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        assert int(cookie['max-age']) == settings.SESSION_COOKIE_AGE
        assert Session.objects.get(pk=cookie.value).expire_date > timezone.now() + timedelta(seconds=settings.SESSION_COOKIE_AGE - 30)
        account = client.get('/api/v1/auth/me/')
        assert account.status_code == 200
        assert 'no-store' in account.headers['Cache-Control']
        assert 'error=' in client.get(callback, {'state': params['state'][0], 'code': 'code'}).url
        user = ExternalIdentity.objects.get().user
        user.is_active = False
        user.save()
        account = client.get('/api/v1/auth/me/')
        assert account.status_code == 401
        assert 'no-store' in account.headers['Cache-Control']


@pytest.mark.django_db
def test_logout_requires_csrf():
    client = Client(enforce_csrf_checks=True)
    assert client.post('/api/v1/auth/logout/').status_code == 403
    assert client.get('/api/v1/auth/csrf/').status_code == 204
    token = client.cookies['csrftoken'].value
    assert client.post('/api/v1/auth/logout/', HTTP_X_CSRFTOKEN=token).status_code == 204


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID='client', GOOGLE_CLIENT_SECRET='secret', GOOGLE_REDIRECT_URI='https://example.com/callback')
def test_callback_rejects_deleted_session():
    client = Client()
    start = client.get('/api/v1/auth/google/start/')
    state = parse_qs(urlparse(start.url).query)['state'][0]
    client.session.delete()
    with patch('users.views.requests.post') as exchange:
        response = client.get('/api/v1/auth/google/callback/', {'state': state, 'code': 'code'})
    assert 'error=' in response.url
    exchange.assert_not_called()


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID='client', GOOGLE_CLIENT_SECRET='secret', GOOGLE_REDIRECT_URI='https://example.com/callback')
def test_returning_identity_and_invalid_nonce():
    client = Client()
    with patch('users.views.requests.post') as exchange, patch('users.views.id_token.verify_oauth2_token') as verify:
        exchange.return_value.json.return_value = {'id_token': 'token'}
        for nonce_valid in (True, True, False):
            start = client.get('/api/v1/auth/google/start/')
            params = parse_qs(urlparse(start.url).query)
            verify.return_value = {'iss': 'https://accounts.google.com', 'sub': 'subject', 'nonce': params['nonce'][0] if nonce_valid else 'invalid'}
            result = client.get('/api/v1/auth/google/callback/', {'state': params['state'][0], 'code': 'code'})
            assert ('error=' in result.url) is not nonce_valid
        assert ExternalIdentity.objects.count() == 1
        assert not ExternalIdentity.objects.get().user.has_usable_password()


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID='client', GOOGLE_CLIENT_SECRET='secret', GOOGLE_REDIRECT_URI='https://example.com/callback')
def test_start_throttled_and_redis_unavailable():
    from users.rate_limit import RateLimitUnavailableError

    client = Client()
    with patch('users.views.check_limit', return_value=42):
        response = client.get('/api/v1/auth/google/start/')
    assert response.status_code == 429
    assert response['Retry-After'] == '42'
    with patch('users.views.check_limit', side_effect=RateLimitUnavailableError):
        assert client.get('/api/v1/auth/google/start/').status_code == 503
        assert client.get('/api/v1/auth/google/callback/').status_code == 503


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID='client', GOOGLE_CLIENT_SECRET='secret', GOOGLE_REDIRECT_URI='https://example.com/callback')
def test_identity_limit_runs_only_after_verified_token():
    client = Client()
    start = client.get('/api/v1/auth/google/start/')
    params = parse_qs(urlparse(start.url).query)
    claims = {'iss': 'https://accounts.google.com', 'sub': 'subject', 'nonce': params['nonce'][0]}
    with patch('users.views.requests.post') as exchange, patch('users.views.id_token.verify_oauth2_token', return_value=claims):
        exchange.return_value.json.return_value = {'id_token': 'token'}
        with patch('users.views.check_limit', side_effect=[0, 30]) as limiter:
            response = client.get('/api/v1/auth/google/callback/', {'state': params['state'][0], 'code': 'code'})
    assert 'error=' in response.url
    assert limiter.call_args_list[1].args == ('identity', 'https://accounts.google.com:subject', 20)
    assert not ExternalIdentity.objects.exists()


@pytest.mark.django_db
def test_expired_session_and_authenticated_logout():
    user = get_user_model().objects.create_user(username='session-demo')
    browser = Client(enforce_csrf_checks=True)
    browser.force_login(user)
    assert browser.get('/api/v1/auth/me/').status_code == 200
    Session.objects.filter(pk=browser.session.session_key).update(expire_date=timezone.now() - timedelta(seconds=1))
    assert browser.get('/api/v1/auth/me/').status_code == 401
    browser.force_login(user)
    assert browser.get('/api/v1/auth/csrf/').status_code == 204
    assert browser.post('/api/v1/auth/logout/', HTTP_X_CSRFTOKEN=browser.cookies['csrftoken'].value).status_code == 204
    assert browser.get('/api/v1/auth/me/').status_code == 401


@pytest.mark.django_db(transaction=True)
@override_settings(GOOGLE_CLIENT_ID='client', GOOGLE_CLIENT_SECRET='secret', GOOGLE_REDIRECT_URI='https://example.com/callback')
def test_concurrent_callbacks_reuse_one_local_user():
    if connection.vendor != 'postgresql':
        pytest.skip('Requires independent PostgreSQL transactions')
    barrier = Barrier(2)

    def validate(token, *_args, **_kwargs):
        barrier.wait(timeout=10)
        return {'iss': 'https://accounts.google.com', 'sub': 'same-account', 'nonce': token}

    def exchange_token(_url, data, **_kwargs):
        response = Mock()
        response.json.return_value = {'id_token': data['code']}
        return response

    def login_with_provider_fixture():
        close_old_connections()
        try:
            browser = Client()
            result = browser.get('/api/v1/auth/google/start/')
            params = parse_qs(urlparse(result.url).query)
            outcome = browser.get('/api/v1/auth/google/callback/', {'state': params['state'][0], 'code': params['nonce'][0]})
            assert outcome.url == '/'
            return browser.get('/api/v1/auth/me/').json()['id']
        finally:
            close_old_connections()

    with patch('users.views.requests.post', side_effect=exchange_token), patch('users.views.id_token.verify_oauth2_token', side_effect=validate):
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(login_with_provider_fixture), pool.submit(login_with_provider_fixture)]
            account_ids = {future.result(timeout=15) for future in futures}
    assert len(account_ids) == 1
    assert ExternalIdentity.objects.count() == get_user_model().objects.count() == 1
