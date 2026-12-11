from django.conf import settings
from django.contrib import admin
from django.urls import path
from health_check.views import HealthCheckView

from projects import job_views
from projects import views as project_views
from users import views as auth_views
from utils.misc import add_debug_toolbar_urls


health_checks = [
    'health_check.Database',
    'health_check.Cache',
    'health_check.contrib.celery.Ping',
]

urlpatterns = [
    path('api/v1/assets/<uuid:asset_id>/download/', project_views.asset_download),
    path('api/v1/uploads/', project_views.uploads),
    path('api/v1/uploads/<uuid:session_id>/complete/', project_views.upload_complete),
    path('', project_views.manual_preview),
    path('api/v1/projects/', project_views.projects),
    path('api/v1/projects/<uuid:project_id>/', project_views.project_detail),
    path('api/v1/projects/<uuid:project_id>/manual-scene/', project_views.manual_scene),
    path('api/v1/projects/<uuid:project_id>/jobs/', job_views.project_jobs),
    path('api/v1/jobs/<uuid:job_id>/', job_views.job_detail),
    path('api/v1/jobs/<uuid:job_id>/cancel/', job_views.job_cancel),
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
