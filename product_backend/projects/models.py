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
    job = models.OneToOneField('Job', null=True, blank=True, on_delete=models.RESTRICT, related_name='scene')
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


class JobStatus(models.TextChoices):
    PENDING = 'PENDING'
    QUEUED = 'QUEUED'
    RUNNING = 'RUNNING'
    WAITING_PROVIDER = 'WAITING_PROVIDER'
    RETRYING = 'RETRYING'
    VALIDATING = 'VALIDATING'
    SUCCEEDED = 'SUCCEEDED'
    FAILED = 'FAILED'
    CANCELLING = 'CANCELLING'
    CANCELLED = 'CANCELLED'


class Job(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='jobs')
    source_asset = models.ForeignKey(Asset, on_delete=models.PROTECT)
    retry_of = models.ForeignKey('self', null=True, blank=True, on_delete=models.RESTRICT)
    configuration = models.JSONField()
    status = models.CharField(max_length=16, choices=JobStatus, default=JobStatus.PENDING)
    stage_key = models.TextField(null=True)  # noqa: DJ001 - nullable in the database contract
    progress = models.PositiveSmallIntegerField(null=True)
    request_key = models.TextField()
    request_hash = models.CharField(max_length=64)
    lease_until = models.DateTimeField(null=True)
    fence = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True)
    finished_at = models.DateTimeField(null=True)
    error_code = models.TextField(null=True)  # noqa: DJ001 - nullable in the database contract

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['project', 'request_key'], name='unique_project_job_request'),
            models.CheckConstraint(condition=models.Q(status__in=JobStatus.values), name='job_known_status'),
            models.CheckConstraint(
                condition=models.Q(status=JobStatus.SUCCEEDED, progress=100, progress__isnull=False)
                | (~models.Q(status=JobStatus.SUCCEEDED) & models.Q(progress__lt=100))
                | (~models.Q(status=JobStatus.SUCCEEDED) & models.Q(progress__isnull=True)),
                name='job_progress_publication_range',
            ),
        ]
        indexes = [
            models.Index(fields=['project', '-created_at', '-id']),
            models.Index(fields=['status', 'lease_until']),
        ]

    def __str__(self) -> str:
        return str(self.pk)


class JobStage(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='stages')
    stage_key = models.TextField()
    attempt = models.PositiveIntegerField()
    compatibility_hash = models.CharField(max_length=64)
    status = models.TextField()
    artifact = models.ForeignKey(Asset, null=True, on_delete=models.PROTECT)
    metrics = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['job', 'stage_key', 'attempt'], name='unique_job_stage_attempt'),
        ]
        indexes = [models.Index(fields=['job', 'stage_key', 'compatibility_hash', 'status'])]

    def __str__(self) -> str:
        return f'{self.job_id}:{self.stage_key}:{self.attempt}'


class DispatchOutbox(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='dispatches')
    dispatch_number = models.PositiveIntegerField()
    available_at = models.DateTimeField()
    sent_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['job', 'dispatch_number'], name='unique_job_dispatch_number'),
        ]
        indexes = [
            models.Index(
                fields=['available_at'],
                condition=models.Q(sent_at__isnull=True),
                name='outbox_unsent_available_idx',
            )
        ]

    def __str__(self) -> str:
        return f'{self.job_id}:{self.dispatch_number}'
