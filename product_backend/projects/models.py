import uuid

from django.conf import settings
from django.db import models


class Project(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.TextField()
    current_scene = models.ForeignKey('Scene', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=['owner', '-updated_at', '-id'])]

    def __str__(self) -> str:
        return str(self.pk)


class Scene(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='scenes')
    current_revision = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return str(self.pk)


class SceneRevision(models.Model):
    scene = models.ForeignKey(Scene, on_delete=models.CASCADE, related_name='revisions')
    revision = models.PositiveIntegerField()
    schema_version = models.PositiveIntegerField(default=1)
    manifest = models.JSONField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['scene', 'revision'], name='unique_scene_revision')]

    def __str__(self) -> str:
        return f'{self.scene_id}:{self.revision}'


class Asset(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.PROTECT)
    storage_key = models.CharField(max_length=255, unique=True)
    media_type = models.CharField(max_length=32)
    bytes = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    metadata = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return str(self.pk)


class UploadSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, null=True, on_delete=models.SET_NULL)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    staging_key = models.CharField(max_length=255, unique=True)
    verified_key = models.CharField(max_length=255, unique=True)
    expected_bytes = models.PositiveIntegerField()
    claimed_media_type = models.CharField(max_length=32)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    cleaned_at = models.DateTimeField(null=True)
    asset = models.OneToOneField(Asset, null=True, on_delete=models.PROTECT)

    class Meta:
        indexes = [models.Index(fields=['owner', 'created_at'])]

    def __str__(self) -> str:
        return str(self.pk)
