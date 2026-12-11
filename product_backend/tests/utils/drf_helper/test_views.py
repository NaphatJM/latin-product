from typing import Any

import pytest
from rest_framework import status
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory

from utils.drf_helper.constants import CODE_SUCCESS
from utils.drf_helper.constants import MESSAGE_SUCCESS
from utils.drf_helper.pagination import PageNumberPagination
from utils.drf_helper.views import APIView
from utils.drf_helper.views import CreateAPIView
from utils.drf_helper.views import ListAPIView
from utils.drf_helper.views import RetrieveAPIView
from utils.drf_helper.views import UpdateAPIView
from utils.drf_helper.views import encapsulation_result


# Fixtures
@pytest.fixture
def api_rf():
    return APIRequestFactory()


@pytest.fixture
def sample_data():
    return {'name': 'test', 'value': 123}


# Test helper function
def test_encapsulation_result():
    data = {'test': 'data'}
    result = encapsulation_result(data, CODE_SUCCESS, MESSAGE_SUCCESS)

    assert result['status']['code'] == CODE_SUCCESS
    assert result['status']['message'] == MESSAGE_SUCCESS
    assert result['data'] == data


# Mock Serializer for testing
class MockSerializer:
    def __init__(self, data=None, instance=None):
        self.data = data or {}
        self.instance = instance

    def is_valid(self, raise_exception=True):
        return True

    def save(self):
        return self.data


class TestAPIView:
    def test_api_view(self, api_rf, sample_data):
        class TestView(APIView):
            def get(self, request, *args, **kwargs):
                return Response(self.encap_success_overhead(sample_data))

        view = TestView.as_view()
        request = api_rf.get('/fake-url/')
        response = view(request)

        assert response.status_code == status.HTTP_200_OK
        response_data = response.data
        assert response_data['status']['code'] == CODE_SUCCESS
        assert response_data['status']['message'] == MESSAGE_SUCCESS
        assert response_data['data'] == sample_data


class TestCreateAPIView:
    def test_create(self, api_rf, sample_data):
        class TestCreateView(CreateAPIView):
            def get_serializer(self, *args, **kwargs):
                return MockSerializer(data=sample_data)

            def perform_create(self, serializer):
                pass

        view = TestCreateView.as_view()
        request = api_rf.post('/fake-url/', sample_data, format='json')
        response = view(request)

        assert response.status_code == status.HTTP_201_CREATED
        response_data = response.data
        assert response_data['status']['code'] == CODE_SUCCESS
        assert response_data['status']['message'] == MESSAGE_SUCCESS
        assert response_data['data'] == sample_data


class TestRetrieveAPIView:
    def test_retrieve(self, api_rf, sample_data):
        class TestRetrieveView(RetrieveAPIView):
            def get_object(self):
                return sample_data

            def get_serializer(self, *args, **kwargs):
                return MockSerializer(data=sample_data)

        view = TestRetrieveView.as_view()
        request = api_rf.get('/fake-url/')
        response = view(request)

        assert response.status_code == status.HTTP_200_OK
        response_data = response.data
        assert response_data['status']['code'] == CODE_SUCCESS
        assert response_data['data'] == sample_data


class TestUpdateAPIView:
    def test_update(self, api_rf, sample_data):
        class TestUpdateView(UpdateAPIView):
            def get_object(self):
                return sample_data

            def get_serializer(self, *args, **kwargs):
                return MockSerializer(data=sample_data)

        view = TestUpdateView.as_view()
        request = api_rf.put('/fake-url/', sample_data, format='json')
        response = view(request)

        assert response.status_code == status.HTTP_200_OK
        response_data = response.data
        assert response_data['status']['code'] == CODE_SUCCESS
        assert response_data['data'] == sample_data

    def test_prefetched_object_cache(self, api_rf, sample_data):
        class TestPrefetchedObjectCacheView(UpdateAPIView):
            def get_object(self):
                class PrefetchedObjectCacheData:
                    def __getitem__(self, name: str) -> Any:
                        return sample_data[name]

                    _prefetched_objects_cache = sample_data.copy()

                return PrefetchedObjectCacheData()

            def get_serializer(self, *args, **kwargs):
                return MockSerializer(data=sample_data)

        view = TestPrefetchedObjectCacheView.as_view()
        request = api_rf.put('/fake-url/', sample_data, format='json')
        response = view(request)

        assert response.status_code == status.HTTP_200_OK


class TestListAPIView:
    def test_list(self, api_rf, sample_data):
        class TestListView(ListAPIView):
            def get_queryset(self):
                return [sample_data]

            def get_serializer(self, *args, **kwargs):
                return MockSerializer(data=[sample_data])

        view = TestListView.as_view()
        request = api_rf.get('/fake-url/')
        response = view(request)

        assert response.status_code == status.HTTP_200_OK
        response_data = response.data
        assert response_data['status']['code'] == CODE_SUCCESS
        assert isinstance(response_data['data'], list)

    def test_list_with_pagination(self, api_rf, sample_data):
        class CustomPagination(PageNumberPagination):
            page_size_query_param = 'page_size'

        class TestListView(ListAPIView):
            pagination_class = CustomPagination
            page_size = 10

            def get_queryset(self):
                return [sample_data] * 100

            def get_serializer(self, *args, **kwargs):
                return MockSerializer(data=[sample_data])

        view = TestListView.as_view()
        request = api_rf.get('/fake-url/?page=1&page_size=10')
        response = view(request)

        assert response.status_code == status.HTTP_200_OK
        response_data = response.data
        assert response_data['status']['code'] == CODE_SUCCESS
        assert isinstance(response_data['data'], list)
