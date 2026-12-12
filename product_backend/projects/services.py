from typing import Any

from django.db import transaction

from .limits import check_project_budget
from .limits import lock_account
from .models import Project
from .models import Scene
from .models import SceneRevision
from .rooms import build_room


class SceneExistsError(ValueError):
    pass


@transaction.atomic
def create_project(owner_id: int, name: str) -> Project:
    lock_account(owner_id)
    check_project_budget(owner_id)
    return Project.objects.create(owner_id=owner_id, name=name)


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
