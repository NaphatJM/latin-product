import json
import threading
from concurrent.futures import ThreadPoolExecutor

from django.contrib.auth import get_user_model
from django.db import close_old_connections
from django.test import Client
from django.test import TestCase
from django.test import TransactionTestCase

from projects.models import Project
from projects.models import Scene
from projects.rooms import RoomError
from projects.rooms import build_room


class ProjectContractTest(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='owner')
        self.client.force_login(self.user)

    def test_name_timestamp_pagination_and_access(self):
        url = '/api/v1/projects/'
        self.assertEqual(self.client.post(url, data='{"name":12}', content_type='application/json').status_code, 400)
        for name in ('One', 'Two', 'Three'):
            response = self.client.post(url, data=json.dumps({'name': name}), content_type='application/json')
            self.assertEqual(response.status_code, 201)
            self.assertTrue(response.json()['updated_at'].endswith('Z'))
        first = self.client.get(url, {'limit': 2}).json()
        second = self.client.get(url, {'limit': 2, 'cursor': first['next_cursor']}).json()
        self.assertEqual(len({item['id'] for item in first['items'] + second['items']}), 3)
        self.assertIsNone(second['next_cursor'])
        self.assertEqual(self.client.get(url, {'cursor': 'bad'}).status_code, 400)
        self.user.is_active = False
        self.user.save(update_fields=['is_active'])
        self.assertEqual(self.client.get(url).status_code, 401)

    def test_csrf_and_deletion(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post('/api/v1/projects/', data='{"name":"A"}', content_type='application/json').status_code, 403)
        project = Project.objects.create(owner=self.user, name='A')
        response = self.client.post(
            f'/api/v1/projects/{project.pk}/manual-scene/',
            data='{"shape":"rectangle","width":4,"length":5,"height":3}',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 201)
        self.user.delete()
        self.assertFalse(Project.objects.filter(pk=project.pk).exists())
        self.assertFalse(Scene.objects.exists())

    def test_invalid_geometry(self):
        base = {'shape': 'l_shape', 'width': 4, 'length': 5, 'height': 3, 'cutout_width': 2, 'cutout_length': 1}
        for change in (
            {'width': float('nan')},
            {'height': float('inf')},
            {'width': 1e308},
            {'cutout_width': 4},
            {'cutout_width': 1e-12},
            {'length': 0},
        ):
            with self.subTest(change=change), self.assertRaises(RoomError):
                build_room({**base, **change})

    def test_cross_account_project_and_scene_access(self):
        project = Project.objects.create(owner=self.user, name='Private')
        response = self.client.post(
            f'/api/v1/projects/{project.pk}/manual-scene/',
            data='{"shape":"rectangle","width":4,"length":5,"height":3}',
            content_type='application/json',
        )
        scene_id = response.json()['scene_id']
        other = get_user_model().objects.create_user(username='other')
        self.client.force_login(other)
        self.assertEqual(self.client.get('/api/v1/projects/').json()['items'], [])
        self.assertEqual(self.client.get(f'/api/v1/projects/{project.pk}/').status_code, 404)
        self.assertEqual(self.client.get(f'/api/v1/scenes/{scene_id}/').status_code, 404)
        self.assertEqual(
            self.client.post(f'/api/v1/projects/{project.pk}/manual-scene/', data='{}', content_type='application/json').status_code, 404
        )


class ProjectPostgresTest(TransactionTestCase):
    def test_concurrent_manual_creation_has_one_winner(self):
        user = get_user_model().objects.create_user(username='pg-owner')
        project = Project.objects.create(owner=user, name='Room')
        barrier = threading.Barrier(2)

        def create():
            close_old_connections()
            try:
                client = Client()
                client.force_login(get_user_model().objects.get(pk=user.pk))
                barrier.wait(timeout=10)
                return client.post(
                    f'/api/v1/projects/{project.pk}/manual-scene/',
                    data=json.dumps({'shape': 'rectangle', 'width': 4, 'length': 5, 'height': 3}),
                    content_type='application/json',
                ).status_code
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(lambda _: create(), range(2)))
        self.assertEqual(sorted(statuses), [201, 409])
        self.assertEqual(Scene.objects.filter(project=project).count(), 1)
