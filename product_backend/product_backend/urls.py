from django.conf import settings
from django.contrib import admin
from django.urls import path
from health_check.views import HealthCheckView

from utils.misc import add_debug_toolbar_urls


health_checks = [
    'health_check.Database',
    'health_check.Cache',
    'health_check.contrib.celery.Ping',
]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('health/', HealthCheckView.as_view(checks=health_checks)),
]


urlpatterns += add_debug_toolbar_urls(installed_apps=settings.INSTALLED_APPS)
