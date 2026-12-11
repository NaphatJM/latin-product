from typing import Any

from django.db import transaction

from .models import Project
from .models import Scene
from .models import SceneRevision
from .rooms import build_room


class SceneExistsError(ValueError):
    pass


@transaction.atomic
def create_manual_scene(project: Project, user: Any, payload: dict[str, Any]) -> dict[str, Any]:
    room = build_room(payload)
    project = Project.objects.select_for_update().get(pk=project.pk, owner=user)
    if project.current_scene_id is not None:
        raise SceneExistsError
    scene = Scene.objects.create(project=project)
    manifest = {
        'schema_version': 1,
        'scene_id': str(scene.pk),
        'revision': 1,
        'units': 'meter',
        'scale_calibrated': True,
        'up_axis': 'Y',
        'room': {'source': 'manual', **room},
        'objects': [],
    }
    SceneRevision.objects.create(scene=scene, revision=1, manifest=manifest, created_by=user)
    project.current_scene = scene
    project.save(update_fields=['current_scene', 'updated_at'])
    return manifest
