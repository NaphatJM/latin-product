"""
Use for Customize Base RestFramework Views for this structure

{
    "status": {
        "code": status_code,
        "message": status_message
    },
    "data": data
}
"""

from typing import TypedDict

from rest_framework import status
from rest_framework.generics import CreateAPIView as BaseCreateAPIView
from rest_framework.generics import GenericAPIView
from rest_framework.generics import ListAPIView as BaseListAPIView
from rest_framework.generics import ListCreateAPIView as BaseListCreateAPIView
from rest_framework.generics import RetrieveAPIView as BaseRetrieveAPIView
from rest_framework.generics import RetrieveUpdateAPIView as BaseRetrieveUpdateAPIView
from rest_framework.generics import UpdateAPIView as BaseUpdateAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView as BaseAPIView

from .constants import CODE_SUCCESS
from .constants import MESSAGE_SUCCESS


class StandardResponseStatus(TypedDict):
    code: str
    message: str


class StandardResponse[T](TypedDict):
    status: StandardResponseStatus
    data: T


def encapsulation_result[T](data: T, status_code: str, status_message: str) -> StandardResponse[T]:
    return StandardResponse(status=StandardResponseStatus(code=status_code, message=status_message), data=data)


class APIView(BaseAPIView):
    def encap_success_overhead[T](self, data: T) -> StandardResponse[T]:
        return encapsulation_result(data, CODE_SUCCESS, MESSAGE_SUCCESS)


class CreateAPIView(BaseCreateAPIView):
    def create(self, request: Request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        context = encapsulation_result(serializer.data, CODE_SUCCESS, MESSAGE_SUCCESS)
        return Response(context, status=status.HTTP_201_CREATED, headers=headers)


class UpdateAPIView(BaseUpdateAPIView):
    def update(self, request: Request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        if getattr(instance, '_prefetched_objects_cache', None):
            # If 'prefetch_related' has been applied to a queryset, we need to
            # forcibly invalidate the prefetch cache on the instance.
            instance._prefetched_objects_cache = {}
        context = encapsulation_result(serializer.data, CODE_SUCCESS, MESSAGE_SUCCESS)
        return Response(context)


class RetrieveAPIView(BaseRetrieveAPIView):
    def retrieve(self, request: Request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        context = encapsulation_result(serializer.data, CODE_SUCCESS, MESSAGE_SUCCESS)
        return Response(context)


class ListAPIView(BaseListAPIView, GenericAPIView):
    def list(self, request: Request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        context = encapsulation_result(serializer.data, CODE_SUCCESS, MESSAGE_SUCCESS)
        return Response(context)


class ListCreateAPIView(BaseListCreateAPIView):
    list = ListAPIView.__dict__['list']
    create = CreateAPIView.__dict__['create']


class RetrieveUpdateAPIView(BaseRetrieveUpdateAPIView):
    retrieve = RetrieveAPIView.__dict__['retrieve']
    update = UpdateAPIView.__dict__['update']
