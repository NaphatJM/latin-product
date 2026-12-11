import pytest
from django.urls import URLResolver

from utils.misc import add_debug_toolbar_urls
from utils.misc import import_app


def test_import_app_success_not_installed():
    # Test importing an app that exists but not in installed_apps
    installed_apps: list[str] = []
    result = import_app('json', installed_apps)

    assert result is True
    assert 'json' in installed_apps
    assert len(installed_apps) == 1


def test_import_app_success_already_installed():
    # Test importing an app that exists and is already in installed_apps
    installed_apps = ['json']
    result = import_app('json', installed_apps)

    assert result is True
    assert 'json' in installed_apps
    assert len(installed_apps) == 1  # Should not add duplicate


def test_import_app_failure():
    # Test importing a non-existent app
    installed_apps: list[str] = []
    result = import_app('non_existent_app', installed_apps)

    assert result is False
    assert len(installed_apps) == 0


@pytest.mark.parametrize(
    'debug_mode,installed_apps,expected_type,expected_length',
    [
        (True, ['debug_toolbar'], list, 1),  # Debug mode on, debug_toolbar installed
        (True, [], list, 0),  # Debug mode on, debug_toolbar not installed
        (False, ['debug_toolbar'], list, 0),  # Debug mode off, debug_toolbar installed
        (False, [], list, 0),  # Debug mode off, debug_toolbar not installed
    ],
)
def test_add_debug_toolbar_urls(settings, debug_mode, installed_apps, expected_type, expected_length):
    """
    Test add_debug_toolbar_urls function with different combinations of debug mode and installed apps
    """
    settings.DEBUG = debug_mode

    result = add_debug_toolbar_urls(installed_apps=installed_apps)

    # Check return type
    assert isinstance(result, expected_type)

    # Check length of returned list
    assert len(result) == expected_length

    # If debug toolbar should be active, verify returned URLResolver
    if expected_length > 0:
        assert all(isinstance(url, URLResolver) for url in result)
