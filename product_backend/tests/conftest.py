def pytest_configure():
    """
    Configure Django settings for testing.

    This function is automatically called by pytest before tests run.
    It sets up test-specific settings that override the default settings.

    Usage:
    - No explicit call needed; pytest automatically invokes this function
    - Used to configure API credentials for authentication in tests
    - These settings are used by BasicAuthenPermission and CMBasicAuthenPermission
    """
    pass
