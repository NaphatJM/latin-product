import json
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .catalog_views import variant_json
from .models import Cart
from .models import MockCheckout
from .scene_saves import placeable_variants


class CheckoutConflictError(ValueError):
    pass


def lock_active_account(owner_id: int) -> None:
    get_user_model().objects.select_for_update().get(pk=owner_id, is_active=True)


def active_cart(owner_id: int) -> Cart:
    return Cart.objects.get_or_create(owner_id=owner_id, closed_at__isnull=True)[0]


def quote(cart: Cart) -> dict[str, Any]:
    items = list(cart.items.select_related('variant').order_by('variant_id'))
    variants = {variant.pk: variant for variant in placeable_variants().filter(pk__in=[row.variant_id for row in items]).prefetch_related('sources')}
    lines = []
    currencies = set()
    total = Decimal('0.00')
    for item in items:
        variant = variants.get(item.variant_id)
        amount = variant.demo_price if variant is not None else None
        line = {
            'variant_id': str(item.variant_id),
            'name': item.variant.name,
            'quantity': item.quantity,
            'available': amount is not None,
            'unit_price': None,
            'subtotal': None,
            'sources': variant_json(variant)['sources'] if variant is not None else [],
        }
        if amount is not None and variant is not None:
            currencies.add(variant.demo_currency)
            subtotal = amount * item.quantity
            total += subtotal
            line['unit_price'] = {'amount': str(amount), 'currency': variant.demo_currency}
            line['subtotal'] = {'amount': str(subtotal), 'currency': variant.demo_currency}
        lines.append(line)
    can_checkout = bool(lines and len(currencies) == 1 and all(line['available'] for line in lines))
    combined = {'amount': str(total), 'currency': next(iter(currencies))} if can_checkout else None
    version = salted_hmac('demo-cart', json.dumps([str(cart.pk), cart.revision, lines], sort_keys=True), algorithm='sha256').hexdigest()
    return {'id': str(cart.pk), 'version': version, 'demo': True, 'items': lines, 'total': combined, 'can_checkout': can_checkout}


@transaction.atomic
def get_cart(owner_id: int) -> dict[str, Any]:
    lock_active_account(owner_id)
    return quote(active_cart(owner_id))


@transaction.atomic
def set_cart_item(owner_id: int, variant_id: UUID, quantity: int) -> dict[str, Any]:
    lock_active_account(owner_id)
    cart = active_cart(owner_id)
    existing = cart.items.filter(variant_id=variant_id).first()
    if quantity:
        if not placeable_variants().filter(pk=variant_id, demo_price__isnull=False).exists():
            raise CheckoutConflictError('variant_unavailable')
        if existing is not None and existing.quantity == quantity:
            return quote(cart)
        cart.items.update_or_create(variant_id=variant_id, defaults={'quantity': quantity})
    else:
        if existing is None:
            return quote(cart)
        existing.delete()
    cart.revision += 1
    cart.save(update_fields=['revision'])
    return quote(cart)


@transaction.atomic
def confirm_checkout(owner_id: int, attempt_key: str, version: str) -> tuple[MockCheckout, bool]:
    lock_active_account(owner_id)
    previous = MockCheckout.objects.filter(owner_id=owner_id, attempt_key=attempt_key).first()
    if previous is not None:
        if previous.reviewed_version != version:
            raise CheckoutConflictError('checkout_key_conflict')
        return previous, True
    cart = active_cart(owner_id)
    reviewed = quote(cart)
    if reviewed['version'] != version:
        raise CheckoutConflictError('cart_changed')
    if not reviewed['can_checkout']:
        raise CheckoutConflictError('cart_unavailable')
    checkout = MockCheckout.objects.create(
        owner_id=owner_id,
        cart=cart,
        attempt_key=attempt_key,
        reviewed_version=version,
        snapshot={'demo': True, 'status': 'simulated_paid', 'items': reviewed['items'], 'total': reviewed['total']},
    )
    cart.closed_at = timezone.now()
    cart.save(update_fields=['closed_at'])
    active_cart(owner_id)
    return checkout, False
