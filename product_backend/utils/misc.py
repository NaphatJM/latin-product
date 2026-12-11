from django.urls import URLPattern
from django.urls import URLResolver


def import_app(app: str, installed_apps: list[str]) -> bool:
    try:
        __import__(app)
        if app not in installed_apps:
            installed_apps.append(app)
        return True
    except ImportError:
        pass
    return False


def add_debug_toolbar_urls(installed_apps: list[str]) -> list[URLPattern | URLResolver]:
    """Add debug toolbar URLs if settings.DEBUG is True and debug_toolbar is installed"""
    if 'debug_toolbar' in installed_apps:
        from debug_toolbar.toolbar import debug_toolbar_urls

        return debug_toolbar_urls()
    return []
