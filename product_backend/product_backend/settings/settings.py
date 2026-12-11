from celery.schedules import crontab

from utils.misc import import_app

from .base import *  # noqa: F403
from .base import INSTALLED_APPS
from .base import MIDDLEWARE
from .base import configs


DEBUG = configs.bool('DEBUG', default=True)

THIRD_PARTY_APPS = [
    'health_check',
]
LOCAL_APPS = [
    'users',
    'projects',
]

INSTALLED_APPS += [
    *THIRD_PARTY_APPS,
    *LOCAL_APPS,
]

AUTH_USER_MODEL = 'users.User'
GOOGLE_CLIENT_ID = configs.str('GOOGLE_CLIENT_ID', default='')
GOOGLE_CLIENT_SECRET = configs.str('GOOGLE_CLIENT_SECRET', default='')
GOOGLE_REDIRECT_URI = configs.str('GOOGLE_REDIRECT_URI', default='')

# django-extensions is a dev dependency; production images install without it.
import_app('django_extensions', INSTALLED_APPS)
SHELL_PLUS = 'ipython'

# Debug Toolbar, only available in development mode, not production or test
if DEBUG:
    if import_app('debug_toolbar', INSTALLED_APPS):
        INTERNAL_IPS = ['127.0.0.1']
        MIDDLEWARE.insert(
            MIDDLEWARE.index('django.middleware.common.CommonMiddleware') + 1,
            'debug_toolbar.middleware.DebugToolbarMiddleware',
        )


# Celery settings
CELERY_BROKER_URL = configs.str('REDIS_URL', default='redis://localhost:6379/0')
CELERY_RESULT_BACKEND = configs.str('REDIS_URL', default='redis://localhost:6379/0')
AUTH_RATE_LIMIT_REDIS_URL = configs.str('AUTH_RATE_LIMIT_REDIS_URL', default=CELERY_BROKER_URL)

# Message settings
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'

# Time settings
CELERY_TIMEZONE = TIME_ZONE  # noqa: F405
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60  # 30 minutes

# Queue settings
CELERY_TASK_DEFAULT_QUEUE = 'product_backend'
CELERY_TASK_DEFAULT_EXCHANGE = 'product_backend'
CELERY_TASK_DEFAULT_ROUTING_KEY = 'product_backend'

# Broker settings
CELERY_BROKER_CONNECTION_RETRY = True
CELERY_BROKER_CONNECTION_MAX_RETRIES = 0
CELERY_BROKER_TRANSPORT_OPTIONS = {
    'visibility_timeout': 3600,  # 1 hour
    'fanout_prefix': True,
    'fanout_patterns': True,
}

# Task settings
CELERY_TASK_ROUTES = {
    'your_app.tasks.*': {'queue': 'default'},
    'product_backend.tasks.high_priority': {'queue': 'high_priority'},
}

CELERY_TASK_ANNOTATIONS = {
    'tasks.add': {'rate_limit': '10/s'},
    '*': {
        'rate_limit': '20/m',
        'time_limit': 30 * 60,  # 30 minutes
        'soft_time_limit': 25 * 60,  # 25 minutes
    },
}

# Testing settings
UPLOAD_STORAGE = (
    configs.str('UPLOAD_BUCKET', default=''),
    configs.str('UPLOAD_S3_ENDPOINT', default=''),
    configs.str('UPLOAD_S3_PUBLIC_ENDPOINT', default=''),
)
UPLOAD_URL_SECONDS = configs.int('UPLOAD_URL_SECONDS', default=300)

CELERY_TASK_ALWAYS_EAGER = configs.bool('CELERY_TASK_ALWAYS_EAGER', default=False)
CELERY_TASK_EAGER_PROPAGATES = True


# Beat settings
CELERY_BEAT_SCHEDULE = {
    # Example schedule
    'add-every-30-seconds': {'task': 'product_backend.tasks.add', 'schedule': 30.0, 'args': (16, 16)},
    'multiply-every-morning': {
        'task': 'product_backend.tasks.multiply',
        'schedule': crontab(hour=7, minute=30),
        'args': (4, 4),
    },
}
