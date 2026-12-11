from asgiref.sync import async_to_sync
from asgiref.testing import ApplicationCommunicator

from product_backend.asgi import application


async def get_status(path: str) -> int:
    scope = {'type': 'http', 'http_version': '1.1', 'method': 'GET', 'path': path, 'query_string': b'', 'headers': []}
    communicator = ApplicationCommunicator(application, scope)
    await communicator.send_input({'type': 'http.request', 'body': b''})
    response_start = await communicator.receive_output(timeout=5)
    await communicator.wait(timeout=5)
    return response_start['status']


def test_asgi_application_serves_http_requests():
    assert async_to_sync(get_status)('/route-that-does-not-exist/') == 404
