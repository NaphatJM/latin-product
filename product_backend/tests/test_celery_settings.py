from product_backend.celery import app
from projects.tasks import reconcile_media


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
    assert app.conf.beat_schedule == {
        'reconcile-mock-photo': {'task': 'projects.tasks.reconcile_mock_photo', 'schedule': 10.0},
        'reconcile-media': {'task': 'projects.tasks.reconcile_media', 'schedule': 3600.0},
    }


def test_reconciliation_uses_separate_queue_with_bounded_media_runtime():
    router = app.amqp.router
    assert router.route({}, 'projects.tasks.reconcile_media')['queue'].name == 'media_maintenance'
    assert router.route({}, 'projects.tasks.reconcile_mock_photo')['queue'].name == 'job_control'
    assert router.route({}, 'projects.tasks.run_mock_photo')['queue'].name == 'product_backend'
    assert (reconcile_media.soft_time_limit, reconcile_media.time_limit) == (210, 240)
