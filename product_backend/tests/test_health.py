from unittest.mock import MagicMock
from unittest.mock import patch

from django.conf import settings
from django.test import Client
from django.test import TestCase

from product_backend.urls import health_checks


class HealthCheckTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_health_check_app_is_installed(self):
        self.assertIn('health_check', settings.INSTALLED_APPS)

    def test_health_checks_match_enabled_features(self):
        self.assertEqual(health_checks[0], 'health_check.Database')
        self.assertIn('health_check.Cache', health_checks)
        self.assertIn('health_check.contrib.celery.Ping', health_checks)

    def test_health_endpoint_returns_json_ok(self):
        worker = 'celery@worker'
        inspect = MagicMock()
        inspect.active_queues.return_value = {
            worker: [{'name': 'product_backend'}],
        }
        with (
            patch('celery.app.control.Control.ping', return_value=[{worker: {'ok': 'pong'}}]),
            patch('celery.app.control.Control.inspect', return_value=inspect),
        ):
            response = self.client.get('/health/', {'format': 'json'})

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(
            any(key.startswith('Database') and status == 'OK' for key, status in payload.items()),
        )
        self.assertTrue(
            any(key.startswith('Cache') and status == 'OK' for key, status in payload.items()),
        )
        self.assertTrue(
            any(key.startswith('Ping') and status == 'OK' for key, status in payload.items()),
        )
        self.assertTrue(all(status == 'OK' for status in payload.values()))
