import os


cmd = [
    'gunicorn',
    'product_backend.wsgi:application',
    '--bind',
    f'0.0.0.0:{os.getenv("GUNICORN_PORT", "8000")}',
    '--workers',
    os.getenv('GUNICORN_WORKERS', '1'),
    '--threads',
    os.getenv('GUNICORN_THREADS', '2'),
    '--worker-class',
    os.getenv('GUNICORN_WORKER_CLASS', 'gthread'),
    '--worker-connections',
    os.getenv('GUNICORN_WORKER_CONNECTIONS', '1000'),
    '--max-requests',
    os.getenv('GUNICORN_MAX_REQUESTS', '1000'),
    '--max-requests-jitter',
    os.getenv('GUNICORN_MAX_REQUESTS_JITTER', '50'),
    '--timeout',
    os.getenv('GUNICORN_TIMEOUT', '30'),
    '--keep-alive',
    os.getenv('GUNICORN_KEEP_ALIVE', '5'),
    '--log-level',
    os.getenv('GUNICORN_LOG_LEVEL', 'info'),
    '--access-logfile',
    '-',
    '--access-logformat',
    '%(h)s %(l)s %(u)s %(t)s "%(m)s %(U)s %(H)s" %(s)s %(b)s "%(a)s"',
    '--error-logfile',
    '-',
    '--capture-output',
    '--enable-stdio-inheritance',
]

os.execvp('gunicorn', cmd)
