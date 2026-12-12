import json

import pytest
from django.contrib.auth import get_user_model

from projects.models import Scene
from projects.rooms import BUILDERS
from projects.rooms import ManualRoomBuilder
from projects.rooms import RoomError
from projects.rooms import build_room


@pytest.mark.django_db
def test_manual_rooms_and_access(client):
    user = get_user_model().objects.create_user(username='owner')
    other = get_user_model().objects.create_user(username='other')
    assert client.get('/api/v1/projects/').status_code == 401
    client.force_login(user)
    for payload in (
        {'shape': 'rectangle', 'width': 4, 'length': 5, 'height': 2.8},
        {'shape': 'l_shape', 'width': 6, 'length': 5, 'height': 3, 'cutout_width': 2, 'cutout_length': 1},
    ):
        project = client.post('/api/v1/projects/', data=json.dumps({'name': 'Room'}), content_type='application/json').json()
        url = f'/api/v1/projects/{project["id"]}/manual-scene/'
        invalid = client.post(url, data=json.dumps({**payload, 'width': -1}), content_type='application/json')
        assert invalid.status_code == 400
        response = client.post(url, data=json.dumps(payload), content_type='application/json')
        assert response.status_code == 201
        manifest = response.json()
        assert client.get(f'/api/v1/scenes/{manifest["scene_id"]}/').json()['manifest'] == manifest
        assert client.post(url, data=json.dumps(payload), content_type='application/json').status_code == 409
        client.force_login(other)
        assert client.get(f'/api/v1/projects/{project["id"]}/').status_code == 404
        assert client.get(f'/api/v1/scenes/{manifest["scene_id"]}/').status_code == 404
        assert client.post(url, data=json.dumps(payload), content_type='application/json').status_code == 404
        client.force_login(user)
    assert Scene.objects.count() == 2


def test_extra_builder_can_be_registered(monkeypatch):
    class CustomBuilder(ManualRoomBuilder):
        def build(self, data):
            return {'shape': data['shape'], 'height': 3, 'openings': [], 'footprint': [[0, 0], [1, 0], [0, 1]]}

    monkeypatch.setitem(BUILDERS, 'custom', CustomBuilder())
    assert build_room({'shape': 'custom'})['shape'] == 'custom'


def test_builder_rejects_invalid_footprint(monkeypatch):
    class InvalidBuilder(ManualRoomBuilder):
        def build(self, data):
            return {'shape': 'custom', 'height': 3, 'openings': [], 'footprint': [[0, 0], [1, 1], [0, 1], [1, 0]]}

    monkeypatch.setitem(BUILDERS, 'custom', InvalidBuilder())
    with pytest.raises(RoomError):
        build_room({'shape': 'custom'})


@pytest.mark.django_db
def test_openings_round_trip_and_rejection(client):
    user = get_user_model().objects.create_user(username='openings-owner')
    client.force_login(user)
    project = client.post('/api/v1/projects/', data=json.dumps({'name': 'Room'}), content_type='application/json').json()
    url = f'/api/v1/projects/{project["id"]}/manual-scene/'
    door = {'wall': 0, 'type': 'door', 'offset': 0.5, 'width': 0.9, 'height': 2.1, 'sill': 0}
    window = {'wall': 1, 'type': 'window', 'offset': 1, 'width': 1, 'height': 1, 'sill': 1}
    payload = {'shape': 'rectangle', 'width': 4, 'length': 5, 'height': 2.8, 'openings': [door, window]}
    for invalid in (
        {**door, 'wall': 4},
        {**door, 'sill': 0.1},
        {**door, 'offset': 3.5},
        {**window, 'height': 2},
        {**door, 'width': float('nan')},
    ):
        assert client.post(url, data=json.dumps({**payload, 'openings': [invalid]}), content_type='application/json').status_code == 400
    assert client.post(url, data=json.dumps({**payload, 'openings': [door, door]}), content_type='application/json').status_code == 400
    response = client.post(url, data=json.dumps(payload), content_type='application/json')
    assert response.status_code == 201
    manifest = response.json()
    assert manifest['room']['openings'] == [door, window]
    assert client.get(f'/api/v1/scenes/{manifest["scene_id"]}/').json()['manifest'] == manifest


def test_l_shape_opening_on_cutout_wall():
    opening = {'wall': 2, 'type': 'window', 'offset': 0.5, 'width': 1, 'height': 1, 'sill': 1}
    room = build_room({'shape': 'l_shape', 'width': 6, 'length': 5, 'height': 3, 'cutout_width': 2, 'cutout_length': 1, 'openings': [opening]})
    assert room['openings'] == [opening]
    with pytest.raises(RoomError):
        build_room(
            {'shape': 'l_shape', 'width': 6, 'length': 5, 'height': 3, 'cutout_width': 2, 'cutout_length': 1, 'openings': [{**opening, 'width': 2}]}
        )
