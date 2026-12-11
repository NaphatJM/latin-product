from unittest.mock import patch
from urllib.parse import parse_qs
from urllib.parse import urlparse

import pytest
from django.test import Client
from django.test import override_settings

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
        assert client.get(callback, {'state': params['state'][0], 'code': 'code'}).status_code == 302
        assert client.get('/api/v1/auth/me/').status_code == 200
        assert 'error=' in client.get(callback, {'state': params['state'][0], 'code': 'code'}).url
        user = ExternalIdentity.objects.get().user
        user.is_active = False
        user.save()
        assert client.get('/api/v1/auth/me/').status_code == 401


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
