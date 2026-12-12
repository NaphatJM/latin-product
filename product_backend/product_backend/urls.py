import json
from pathlib import Path

from django.conf import settings
from django.contrib import admin
from django.http import HttpRequest
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.http import require_GET
from health_check.views import HealthCheckView

from projects import catalog_views
from projects import checkout_views
from projects import job_views
from projects import share_views
from projects import views as project_views
from users import views as auth_views
from utils.misc import add_debug_toolbar_urls


health_checks = [
    'health_check.Database',
    'health_check.Cache',
    'health_check.contrib.celery.Ping',
]


@require_GET
def openapi(_request: HttpRequest) -> JsonResponse:
    document = json.loads(Path(__file__).with_name('openapi.json').read_text(encoding='utf-8'))
    document['components']['securitySchemes']['DjangoSession']['name'] = settings.SESSION_COOKIE_NAME
    document['x-csrf-cookie-name'] = settings.CSRF_COOKIE_NAME
    return JsonResponse(document)


urlpatterns = [
    path('api/v1/openapi.json', openapi),
    path('api/v1/catalog/products/', catalog_views.products),
    path('api/v1/templates/', share_views.templates),
    path('api/v1/templates/<uuid:template_id>/copy/', share_views.template_copy),
    path('api/v1/scenes/<uuid:scene_id>/shares/', share_views.scene_shares),
    path('api/v1/shares/<str:token>/', share_views.share_detail),
    path('api/v1/shares/<str:token>/copy/', share_views.share_copy),
    path('api/v1/shares/<str:token>/assets/<uuid:asset_id>/', share_views.share_asset, name='share-asset'),
    path('api/v1/cart/', checkout_views.cart),
    path('api/v1/cart/items/<uuid:variant_id>/', checkout_views.cart_item),
    path('api/v1/cart/checkout/', checkout_views.checkout),
    path('api/v1/assets/<uuid:asset_id>/download/', project_views.asset_download),
    path('api/v1/uploads/', project_views.uploads),
    path('api/v1/uploads/<uuid:session_id>/complete/', project_views.upload_complete),
    path('', project_views.manual_preview),
    path('api/v1/projects/', project_views.projects),
    path('api/v1/projects/<uuid:project_id>/', project_views.project_detail),
    path('api/v1/projects/<uuid:project_id>/manual-scene/', project_views.manual_scene),
    path('api/v1/projects/<uuid:project_id>/jobs/', job_views.project_jobs),
    path('api/v1/mock-photo/reference/', job_views.mock_reference),
    path('api/v1/jobs/<uuid:job_id>/', job_views.job_detail),
    path('api/v1/jobs/<uuid:job_id>/cancel/', job_views.job_cancel),
    path('api/v1/jobs/<uuid:job_id>/retry/', job_views.job_retry),
    path('api/v1/scenes/<uuid:scene_id>/', project_views.scene_detail),
    path('signin/', auth_views.sign_in_page),
    path('api/v1/auth/google/start/', auth_views.start),
    path('api/v1/auth/google/callback/', auth_views.callback),
    path('api/v1/auth/csrf/', auth_views.csrf),
    path('api/v1/auth/logout/', auth_views.sign_out),
    path('api/v1/auth/me/', auth_views.me),
    path('admin/', admin.site.urls),
    path('health/', HealthCheckView.as_view(checks=health_checks)),
]


urlpatterns += add_debug_toolbar_urls(installed_apps=settings.INSTALLED_APPS)
