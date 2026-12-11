from .settings import *  # noqa: F403
from .settings import TEMPLATES


DEBUG = True

TEMPLATES[0]['OPTIONS']['debug'] = True

# Avoid requiring `collectstatic` before running tests — the manifest storage
# needs a populated manifest.json that only collectstatic generates.
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}
