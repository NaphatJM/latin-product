"""
{
    "status": {
        "code": status_code,
        "message": status_message
    },
    "links": {
        "next": next_link,
        "previous": previous_link
    },
    "count": count,
    "data": data
}
"""

from rest_framework.pagination import PageNumberPagination as BasePageNumberPagination
from rest_framework.response import Response

from .constants import CODE_SUCCESS
from .constants import MESSAGE_SUCCESS


class PageNumberPagination(BasePageNumberPagination):
    page_size_query_param: str | None = None

    def get_paginated_response(self, data) -> Response:
        assert self.page is not None, 'paginate_queryset() must run before get_paginated_response()'
        return Response(
            {
                'status': {'code': CODE_SUCCESS, 'message': MESSAGE_SUCCESS},
                'links': {'next': self.get_next_link(), 'previous': self.get_previous_link()},
                'count': self.page.paginator.count,
                'data': data,
            }
        )
