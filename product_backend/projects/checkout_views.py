from uuid import UUID

from django.contrib.auth import get_user_model
from django.http import HttpRequest
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.views.decorators.http import require_http_methods
from django.views.decorators.http import require_POST
from rest_framework import serializers

from .checkout import CheckoutConflictError
from .checkout import confirm_checkout
from .checkout import get_cart
from .checkout import set_cart_item
from .scene_saves import StrictSerializer
from .views import authorized
from .views import body
from .views import upload_error


class QuantityInput(StrictSerializer):
    quantity = serializers.IntegerField(min_value=0, max_value=2_147_483_647)

    def to_internal_value(self, data):
        if not isinstance(data, dict) or type(data.get('quantity')) is not int:
            raise serializers.ValidationError('Quantity must be an integer.')
        return super().to_internal_value(data)


class CheckoutInput(StrictSerializer):
    version = serializers.RegexField(r'\A[0-9a-f]{64}\Z', trim_whitespace=False)


@require_GET
def cart(request: HttpRequest) -> JsonResponse:
    if not authorized(request):
        return upload_error('authentication_required', 401)
    assert request.user.pk is not None
    try:
        payload = get_cart(request.user.pk)
    except get_user_model().DoesNotExist:
        return upload_error('authentication_required', 401)
    return JsonResponse(payload, headers={'Cache-Control': 'no-store'})


@require_http_methods(['PUT'])
def cart_item(request: HttpRequest, variant_id: UUID) -> JsonResponse:
    if not authorized(request):
        return upload_error('authentication_required', 401)
    assert request.user.pk is not None
    try:
        serializer = QuantityInput(data=body(request))
    except ValueError:
        return upload_error('invalid_cart_item', 400)
    if not serializer.is_valid():
        return upload_error('invalid_cart_item', 400)
    try:
        payload = set_cart_item(request.user.pk, variant_id, serializer.validated_data['quantity'])
    except get_user_model().DoesNotExist:
        return upload_error('authentication_required', 401)
    except CheckoutConflictError as exc:
        return upload_error(str(exc), 409)
    return JsonResponse(payload, headers={'Cache-Control': 'no-store'})


@require_POST
def checkout(request: HttpRequest) -> JsonResponse:
    if not authorized(request):
        return upload_error('authentication_required', 401)
    assert request.user.pk is not None
    key = request.headers.get('Idempotency-Key', '')
    if not 1 <= len(key) <= 128 or not key.isascii() or not key.isprintable() or key != key.strip():
        return upload_error('invalid_idempotency_key', 400)
    try:
        serializer = CheckoutInput(data=body(request))
    except ValueError:
        return upload_error('invalid_checkout_request', 400)
    if not serializer.is_valid():
        return upload_error('invalid_checkout_request', 400)
    try:
        confirmation, replay = confirm_checkout(request.user.pk, key, serializer.validated_data['version'])
    except get_user_model().DoesNotExist:
        return upload_error('authentication_required', 401)
    except CheckoutConflictError as exc:
        return upload_error(str(exc), 409)
    return JsonResponse({'id': str(confirmation.pk), **confirmation.snapshot}, status=200 if replay else 201, headers={'Cache-Control': 'no-store'})
