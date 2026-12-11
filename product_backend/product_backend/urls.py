from django.conf import settings
from django.contrib import admin
from django.urls import path
from health_check.views import HealthCheckView

from users import views as auth_views
from utils.misc import add_debug_toolbar_urls


health_checks = [
    'health_check.Database',
    'health_check.Cache',
    'health_check.contrib.celery.Ping',
]

urlpatterns = [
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
