import re

from django.test import override_settings
from django.urls import get_resolver
from django.urls import resolve


def test_openapi_covers_product_routes(client):
    response = client.get('/api/v1/openapi.json')
    payload = response.json()
    assert payload['openapi'] == '3.1.0'
    expected = {
        '/' + re.sub(r'<(?:uuid|str):([^>]+)>', r'{\1}', str(pattern.pattern).removeprefix('api/v1/'))
        for pattern in get_resolver().url_patterns
        if str(pattern.pattern).startswith('api/v1/') and str(pattern.pattern) != 'api/v1/openapi.json'
    }
    assert set(payload['paths']) == expected
    for path in payload['paths']:
        resolve('/api/v1' + re.sub(r'\{[^}]+\}', '10000000-0000-4000-8000-000000000000', path))


@override_settings(SESSION_COOKIE_NAME='__Secure-sessionid', CSRF_COOKIE_NAME='__Secure-csrftoken')
def test_openapi_and_csrf_match_secure_cookie_configuration(client):
    schema = client.get('/api/v1/openapi.json').json()
    assert schema['components']['securitySchemes']['DjangoSession']['name'] == '__Secure-sessionid'
    assert schema['x-csrf-cookie-name'] == '__Secure-csrftoken'
    response = client.get('/api/v1/auth/csrf/')
    assert response.status_code == 204
    assert response.headers['X-CSRFToken']
    assert '__Secure-csrftoken' in response.cookies
