from product_backend.celery import app


# Valid CELERY_-namespaced names that Celery also lists as pre-4.0 names, so it flags them regardless.
NAMESPACED_NAMES_SHARED_WITH_OLD_FORMAT = {
    'CELERY_ACCEPT_CONTENT',
    'CELERY_RESULT_BACKEND',
    'CELERY_RESULT_SERIALIZER',
    'CELERY_TASK_SERIALIZER',
    'CELERY_TIMEZONE',
}


def test_settings_use_names_celery_6_still_reads():
    assert app.conf.deprecated_settings == NAMESPACED_NAMES_SHARED_WITH_OLD_FORMAT


def test_broker_settings_reach_celery():
    assert app.conf.broker_connection_retry is True
    assert app.conf.broker_connection_max_retries == 0
    assert app.conf.broker_transport_options == {'visibility_timeout': 3600, 'fanout_prefix': True, 'fanout_patterns': True}


def test_eager_settings_reach_celery():
    assert app.conf.task_always_eager is False
    assert app.conf.task_eager_propagates is True


def test_beat_schedule_reaches_celery():
    assert sorted(app.conf.beat_schedule) == ['add-every-30-seconds', 'multiply-every-morning']
