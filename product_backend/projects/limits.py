from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.utils import timezone

from .models import Project
from .models import SceneRevision
from .models import SharePublication


class ResourceLimitError(ValueError):
    pass


def lock_account(owner_id: int) -> None:
    if get_user_model().objects.select_for_update().filter(pk=owner_id, is_active=True).first() is None:
        raise PermissionDenied


def check_project_budget(owner_id: int) -> None:
    if Project.objects.filter(owner_id=owner_id).count() >= settings.MAX_PROJECTS_PER_ACCOUNT:
        raise ResourceLimitError('project_limit_exceeded')


def check_share_budget(owner_id: int) -> None:
    shares = SharePublication.objects.filter(revision__scene__project__owner_id=owner_id)
    if shares.count() >= settings.MAX_SHARES_PER_ACCOUNT:
        raise ResourceLimitError('share_limit_exceeded')
    if shares.filter(created_at__gt=timezone.now() - timedelta(minutes=1)).count() >= settings.MAX_SHARES_PER_MINUTE:
        raise ResourceLimitError('share_rate_exceeded')


def check_save_budget(owner_id: int, revision: int) -> None:
    if revision >= settings.MAX_SCENE_REVISIONS:
        raise ResourceLimitError('scene_revision_limit_exceeded')
    recent = SceneRevision.objects.filter(created_by_id=owner_id, created_at__gt=timezone.now() - timedelta(minutes=1))
    if recent.count() >= settings.MAX_SCENE_SAVES_PER_MINUTE:
        raise ResourceLimitError('scene_save_rate_exceeded')
