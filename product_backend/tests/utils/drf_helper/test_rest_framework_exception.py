import datetime as dt

import pytest
from django.core.exceptions import PermissionDenied
from django.http import Http404
from rest_framework import exceptions
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIRequestFactory

from utils.drf_helper.rest_exception_handler import exception_handler
from utils.drf_helper.rest_exception_handler import handle_api_exception
from utils.drf_helper.rest_exception_handler import handle_validation_error


@pytest.fixture
def api_request():
    factory = APIRequestFactory()
    return factory.get('/test/')


def test_validation_error(api_request):
    detail = {'name': ['This field is required.'], 'age': ['Must be a number.']}
    exc = exceptions.ValidationError(detail=detail)
    response = exception_handler(exc, {'request': api_request})

    assert response is not None
    assert response.status_code == 400
    response_data = response.data
    assert response_data is not None
    assert response_data['status']['code'] == 'BAD_REQUEST'
    assert '[name]' in response_data['status']['message']
    assert '[age]' in response_data['status']['message']


def test_validation_error_list(api_request):
    detail = ['Invalid input.', 'Another error.']
    exc = exceptions.ValidationError(detail=detail)
    response = exception_handler(exc, {'request': api_request})

    assert response is not None
    assert response.status_code == 400
    response_data = response.data
    assert response_data is not None
    assert response_data['status']['code'] == 'BAD_REQUEST'
    assert 'Invalid input.' in response_data['status']['message']


def test_api_exception(api_request):
    exc = exceptions.APIException('Custom API error')
    exc.status_code = 400
    exc.default_code = 'BAD_REQUEST'
    response = exception_handler(exc, {'request': api_request})

    assert response is not None
    assert response.status_code == 400
    response_data = response.data
    assert response_data is not None
    assert response_data['status']['code'] == 'BAD_REQUEST'
    assert response_data['status']['message'] == 'Custom API error'


def test_404_error(api_request):
    exc = Http404()
    response = exception_handler(exc, {'request': api_request})

    assert response is not None
    assert response.status_code == 404
    response_data = response.data
    assert response_data is not None
    assert response_data['status']['code'] == 'NOT_FOUND'
    assert response_data['status']['message'] == 'Not found.'


def test_permission_denied(api_request):
    exc = PermissionDenied()
    response = exception_handler(exc, {'request': api_request})

    assert response is not None
    assert response.status_code == 403
    response_data = response.data
    assert response_data is not None
    assert response_data['status']['code'] == 'FORBIDDEN'
    assert response_data['status']['message'] == 'Permission denied.'


def test_authentication_failed(api_request):
    exc = exceptions.AuthenticationFailed('Invalid token')
    exc.status_code = 403
    exc.default_code = 'FORBIDDEN'
    response = exception_handler(exc, {'request': api_request})

    assert response is not None
    assert response.status_code == 403
    response_data = response.data
    assert response_data is not None
    assert response_data['status']['code'] == 'FORBIDDEN'
    assert response_data['status']['message'] == 'Invalid token'


def test_unhandled_exception(api_request):
    exc = ValueError('Some random error')
    response = exception_handler(exc, {'request': api_request})

    assert response is not None
    assert response.status_code == 500
    response_data = response.data
    assert response_data is not None
    assert response_data['status']['code'] == 'INTERNAL_SERVER_ERROR'
    assert response_data['status']['message'] == 'Internal server error.'


def test_handle_validation_error():
    exc = ValidationError(detail=[])
    response = handle_validation_error(exc)

    assert response.status_code == 400
    response_data = response.data
    assert response_data is not None
    assert response_data['status']['code'] == 'BAD_REQUEST'
    assert response_data['status']['message'] == 'bad request'


def test_handle_validation_error_with_dict():
    exc = ValidationError(detail={'name': ['This field is required.']})
    response = handle_validation_error(exc)

    assert response.status_code == 400
    response_data = response.data
    assert response_data is not None
    assert response_data['status']['code'] == 'BAD_REQUEST'
    assert response_data['status']['message'] == '[name] This field is required.'


def test_handle_api_exception_wait():
    exc = exceptions.Throttled(wait=10)
    response = handle_api_exception(exc)
    assert response is not None
    assert response.status_code == 429
    assert response.data is not None
    assert response.data['status']['code'] == 'THROTTLED'
    assert response.data['status']['message'] == 'Request was throttled. Expected available in 10 seconds.'
    assert response.headers['Retry-After'] == '10'


def test_handle_api_exception_with_auth_header():
    exc = exceptions.NotAuthenticated()
    setattr(exc, 'auth_header', 'Basic')  # noqa: B010
    response = handle_api_exception(exc)
    assert response is not None
    assert response.status_code == 401
    assert response.data is not None
    assert response.data['status']['code'] == 'NOT_AUTHENTICATED'
    assert response.data['status']['message'] == 'Authentication credentials were not provided.'
    assert response.headers['WWW-Authenticate'] == 'Basic'


def test_handle_api_exception_with_detail_list():
    exc = exceptions.APIException(detail=['Invalid input.', 'Another error.'])
    response = handle_api_exception(exc)
    assert response is not None
    assert response.status_code == 500
    assert isinstance(response.data, list)
    assert response.data[0] == 'Invalid input.'
    assert response.data[1] == 'Another error.'


def test_handle_api_exception_with_invalid_data():
    detail_date = dt.datetime(2025, 1, 1, 12, 0, 0)
    exc = exceptions.APIException(detail=[detail_date])  # type: ignore[list-item]  # non-string detail on purpose
    response = handle_api_exception(exc)
    assert response is not None
    assert response.status_code == 500
    assert isinstance(response.data, list)
    assert response.data[0] == '2025-01-01 12:00:00'


def test_handle_api_exception_with_invalid_error(api_request):
    class CustomError:
        detail = 'invalid error'
        status_code = 500

    exc = CustomError()
    response = exception_handler(exc, {'request': api_request})
    assert response is None
