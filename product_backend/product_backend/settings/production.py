from .settings import *  # noqa: F403
from .settings import DATABASES
from .settings import TEMPLATES
from .settings import configs


DEBUG = False
TEMPLATES[0]['OPTIONS']['debug'] = False

# No default on purpose: a deploy without DJANGO_SECRET_KEY must refuse to start.
SECRET_KEY = configs.str('SECRET_KEY')
ALLOWED_HOSTS = configs.list('ALLOWED_HOSTS', default=['example.com'])

DATABASES['default']['CONN_MAX_AGE'] = configs.int('CONN_MAX_AGE', default=60)

# The app runs behind a TLS-terminating proxy that sets X-Forwarded-Proto.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = configs.bool('SECURE_SSL_REDIRECT', default=True)
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_NAME = '__Secure-sessionid'
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_NAME = '__Secure-csrftoken'
# Start at 60 seconds; raise to 31536000 once HTTPS is confirmed working on every subdomain.
SECURE_HSTS_SECONDS = configs.int('SECURE_HSTS_SECONDS', default=60)
SECURE_HSTS_INCLUDE_SUBDOMAINS = configs.bool('SECURE_HSTS_INCLUDE_SUBDOMAINS', default=True)
SECURE_HSTS_PRELOAD = configs.bool('SECURE_HSTS_PRELOAD', default=True)
SECURE_CONTENT_TYPE_NOSNIFF = True
