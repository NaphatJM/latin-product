from typing import Any
from uuid import UUID

from django.core import signing
from django.http import HttpRequest
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .models import ProductVariant
from .scene_saves import placeable_variants
from .views import authorized
from .views import upload_error


def variant_json(variant: ProductVariant) -> dict[str, Any]:
    return {
        'id': str(variant.pk),
        'name': variant.name,
        'category': variant.category,
        'styles': variant.styles,
        'dimensions': {'width': float(variant.width_m), 'depth': float(variant.depth_m), 'height': float(variant.height_m)},
        'asset_id': str(variant.approved_model_id),
        'demo_price': {'amount': str(variant.demo_price), 'currency': variant.demo_currency} if variant.demo_price is not None else None,
        'sources': [
            {'seller': source.seller, 'product_url': source.product_url or None, 'shop_contact': source.shop_contact or None}
            for source in sorted(variant.sources.all(), key=lambda row: row.pk)
        ],
    }


@require_GET
def products(request: HttpRequest) -> JsonResponse:
    if not authorized(request):
        return upload_error('authentication_required', 401)
    if set(request.GET) - {'style', 'category', 'cursor', 'limit'}:
        return upload_error('invalid_catalog_query', 400)
    style, category = request.GET.get('style', ''), request.GET.get('category', '')
    if max(len(style), len(category)) > 64:
        return upload_error('invalid_catalog_query', 400)
    try:
        limit = min(max(int(request.GET.get('limit', 20)), 1), 100)
        cursor = request.GET.get('cursor')
        after = None
        if cursor:
            value, previous_style, previous_category = signing.loads(cursor, salt='catalog-cursor')
            if (style, category) != (previous_style, previous_category):
                raise ValueError
            after = UUID(value)
    except TypeError, ValueError, AttributeError, signing.BadSignature:
        return upload_error('invalid_catalog_query', 400)
    query = placeable_variants().prefetch_related('sources').order_by('id')
    if style:
        query = query.filter(styles__contains=[style])
    if category:
        query = query.filter(category=category)
    if after:
        query = query.filter(pk__gt=after)
    rows = list(query[: limit + 1])
    next_cursor = signing.dumps([str(rows[limit - 1].pk), style, category], salt='catalog-cursor') if len(rows) > limit else None
    return JsonResponse({'items': [variant_json(variant) for variant in rows[:limit]], 'next_cursor': next_cursor})
