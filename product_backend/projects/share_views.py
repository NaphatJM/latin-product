from datetime import UTC
from datetime import datetime
from time import time
from uuid import UUID

from django.conf import settings
from django.core import signing
from django.http import HttpRequest
from django.http import HttpResponse
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_GET
from django.views.decorators.http import require_http_methods
from django.views.decorators.http import require_POST
from rest_framework import serializers

from .glb import GLB_MEDIA_TYPE
from .glb import MAX_GLB_BYTES
from .limits import ResourceLimitError
from .models import Asset
from .models import SceneRevision
from .models import SharePublication
from .models import Template
from .scene_saves import StrictSerializer
from .sharing import SceneNotShareableError
from .sharing import copy_share
from .sharing import copy_template
from .sharing import current_products
from .sharing import publish_share
from .sharing import revoke_share
from .sharing import share_manifest
from .upload_storage import ObjectMissingError
from .upload_storage import StorageUnavailableError
from .upload_storage import storage
from .views import authorized
from .views import body
from .views import project_json
from .views import signed_asset
from .views import upload_error


SHARE_HEADERS = {'Cache-Control': 'private, no-store', 'Referrer-Policy': 'no-referrer'}


def presentation_url(request: HttpRequest, token: str, asset: Asset) -> dict[str, str]:
    if asset.project_id is None:
        return signed_asset(asset)
    ttl = settings.UPLOAD_URL_SECONDS
    if not 1 <= ttl <= 3600:
        raise StorageUnavailableError
    deadline = int(time()) + ttl
    grant = signing.dumps([token, str(asset.pk), deadline], salt='share-asset')
    route = reverse('share-asset', args=[token, asset.pk], query={'grant': grant})
    return {'url': request.build_absolute_uri(route), 'expires_at': datetime.fromtimestamp(deadline, UTC).isoformat()}


@require_GET
def share_asset(request: HttpRequest, token: str, asset_id: UUID) -> HttpResponse:
    ttl = settings.UPLOAD_URL_SECONDS
    try:
        granted_share, granted_asset, deadline = signing.loads(request.GET.get('grant', ''), salt='share-asset', max_age=ttl)
    except signing.BadSignature, ValueError, TypeError:
        return upload_error('not_found', 404)
    if not 1 <= ttl <= 3600 or (granted_share, granted_asset) != (token, str(asset_id)) or type(deadline) is not int or time() >= deadline:
        return upload_error('not_found', 404)
    publication = SharePublication.objects.select_related('revision').filter(token=token, revoked_at__isnull=True).first()
    if publication is None:
        return upload_error('not_found', 404)
    try:
        manifest = share_manifest(publication.revision)
        if str(asset_id) != manifest['room'].get('background_asset_id'):
            return upload_error('not_found', 404)
        link = publication.revision.asset_references.select_related('asset').get(asset_id=asset_id)
        data = storage().read(link.asset.storage_key, MAX_GLB_BYTES + 1)
        if len(data) != link.asset.bytes or len(data) > MAX_GLB_BYTES:
            raise StorageUnavailableError
    except SceneNotShareableError, ObjectMissingError:
        return upload_error('not_found', 404)
    except StorageUnavailableError:
        return upload_error('storage_unavailable', 503)
    return HttpResponse(data, content_type=GLB_MEDIA_TYPE, headers={**SHARE_HEADERS, 'X-Content-Type-Options': 'nosniff'})


class ShareInput(StrictSerializer):
    revision = serializers.IntegerField(min_value=1)
    kind = serializers.ChoiceField(choices=['layout', 'template'])
    title = serializers.CharField(max_length=255, required=False)
    style = serializers.CharField(max_length=64, required=False)  # type: ignore[assignment]
    room_type = serializers.CharField(max_length=64, required=False)

    def validate(self, attrs):
        if attrs['kind'] == 'template' and not {'title', 'style', 'room_type'} <= attrs.keys():
            raise serializers.ValidationError('Templates require a title, style and room type.')
        return attrs


class CopyInput(StrictSerializer):
    name = serializers.CharField(max_length=255, required=False)


@require_POST
def scene_shares(request: HttpRequest, scene_id: UUID) -> JsonResponse:
    if not authorized(request):
        return upload_error('authentication_required', 401)
    assert request.user.pk is not None
    try:
        serializer = ShareInput(data=body(request))
    except ValueError:
        return upload_error('invalid_share_request', 400)
    if not serializer.is_valid():
        return upload_error('invalid_share_request', 400)
    try:
        publication = publish_share(scene_id, request.user.pk, serializer.validated_data)
    except SceneRevision.DoesNotExist:
        return upload_error('not_found', 404)
    except SceneNotShareableError:
        return upload_error('scene_not_shareable', 422)
    except ResourceLimitError as exc:
        return upload_error(str(exc), 429)
    return JsonResponse({'token': publication.pk, 'view_url': f'/shares/{publication.pk}/'}, status=201)


@require_http_methods(['GET', 'DELETE'])
def share_detail(request: HttpRequest, token: str) -> HttpResponse:
    if request.method == 'DELETE':
        if not authorized(request):
            return upload_error('authentication_required', 401)
        assert request.user.pk is not None
        return HttpResponse(status=204) if revoke_share(token, request.user.pk) else upload_error('not_found', 404)
    publication = SharePublication.objects.select_related('revision').filter(token=token, revoked_at__isnull=True).first()
    if publication is None:
        return upload_error('not_found', 404)
    try:
        manifest = share_manifest(publication.revision)
        urls = {
            str(link.asset_id): presentation_url(request, token, link.asset) for link in publication.revision.asset_references.select_related('asset')
        }
    except SceneNotShareableError:
        return upload_error('not_found', 404)
    except StorageUnavailableError:
        return upload_error('storage_unavailable', 503)
    return JsonResponse(
        {
            'title': publication.title,
            'kind': publication.kind,
            'style': publication.style or None,
            'room_type': publication.room_type or None,
            'manifest': manifest,
            'asset_urls': urls,
            'products': current_products(publication.products),
        },
        headers=SHARE_HEADERS,
    )


def copy_response(request: HttpRequest, identifier: str | UUID) -> JsonResponse:
    if not authorized(request):
        return upload_error('authentication_required', 401)
    assert request.user.pk is not None
    try:
        serializer = CopyInput(data=body(request) if request.body else {})
    except ValueError:
        return upload_error('invalid_copy_request', 400)
    if not serializer.is_valid():
        return upload_error('invalid_copy_request', 400)
    name = serializer.validated_data.get('name')
    try:
        if isinstance(identifier, UUID):
            project = copy_template(identifier, request.user.pk, name)
        else:
            project = copy_share(identifier, request.user.pk, name)
    except SharePublication.DoesNotExist, Template.DoesNotExist, SceneNotShareableError:
        return upload_error('not_found', 404)
    except ResourceLimitError as exc:
        return upload_error(str(exc), 429)
    return JsonResponse(project_json(project), status=201)


@require_POST
def share_copy(request: HttpRequest, token: str) -> JsonResponse:
    return copy_response(request, token)


@require_POST
def template_copy(request: HttpRequest, template_id: UUID) -> JsonResponse:
    return copy_response(request, template_id)


@require_GET
def templates(request: HttpRequest) -> JsonResponse:
    if not authorized(request):
        return upload_error('authentication_required', 401)
    if set(request.GET) - {'style', 'room_type', 'cursor', 'limit'}:
        return upload_error('invalid_template_query', 400)
    style, room_type = request.GET.get('style', ''), request.GET.get('room_type', '')
    if max(len(style), len(room_type)) > 64:
        return upload_error('invalid_template_query', 400)
    try:
        limit = min(max(int(request.GET.get('limit', 20)), 1), 100)
        cursor = request.GET.get('cursor')
        after = None
        if cursor:
            value, previous_style, previous_room_type = signing.loads(cursor, salt='template-cursor')
            if (style, room_type) != (previous_style, previous_room_type):
                raise ValueError
            after = UUID(value)
    except TypeError, ValueError, AttributeError, signing.BadSignature:
        return upload_error('invalid_template_query', 400)
    query = Template.objects.order_by('id')
    if style:
        query = query.filter(style=style)
    if room_type:
        query = query.filter(room_type=room_type)
    if after:
        query = query.filter(pk__gt=after)
    rows = list(query[: limit + 1])
    next_cursor = signing.dumps([str(rows[limit - 1].pk), style, room_type], salt='template-cursor') if len(rows) > limit else None
    return JsonResponse(
        {
            'items': [{'id': str(row.pk), 'title': row.title, 'style': row.style, 'room_type': row.room_type} for row in rows[:limit]],
            'next_cursor': next_cursor,
        },
    )
