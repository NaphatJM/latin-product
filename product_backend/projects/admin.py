from django.contrib import admin
from django.http import HttpRequest

from .models import ProductSource
from .models import ProductVariant


class ProductSourceInline(admin.TabularInline):
    model = ProductSource
    extra = 0


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'width_m', 'depth_m', 'height_m', 'demo_price', 'demo_currency')
    list_filter = ('category',)
    search_fields = ('name', 'sources__seller')
    readonly_fields = ('approved_model',)
    inlines = (ProductSourceInline,)

    def get_readonly_fields(self, request: HttpRequest, obj=None):
        fields = super().get_readonly_fields(request, obj)
        if obj is not None and obj.approved_model_id is not None:
            return (*fields, 'width_m', 'depth_m', 'height_m')
        return fields

    def get_queryset(self, request: HttpRequest):
        queryset = super().get_queryset(request)
        # The admin opens its change-form transaction before loading the object.
        if request.method == 'POST' and request.resolver_match and request.resolver_match.url_name == 'projects_productvariant_change':
            return queryset.select_for_update()
        return queryset
