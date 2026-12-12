import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone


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
    project = models.ForeignKey(Project, null=True, blank=True, on_delete=models.PROTECT)
    storage_key = models.CharField(max_length=255, unique=True)
    media_type = models.CharField(max_length=32)
    bytes = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    metadata = models.JSONField()
    source_deleted_at = models.DateTimeField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return str(self.pk)


class SceneRevisionAsset(models.Model):
    revision = models.ForeignKey(SceneRevision, on_delete=models.CASCADE, related_name='asset_references')
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name='scene_references')

    class Meta:
        constraints = [models.UniqueConstraint(fields=['revision', 'asset'], name='unique_revision_asset')]

    def __str__(self) -> str:
        return f'{self.revision_id}:{self.asset_id}'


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
    validation_error = models.CharField(max_length=32, blank=True, default='')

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


TERMINAL_JOB_STATES = (JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELLED)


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


def validate_catalog_styles(value: object) -> None:
    if (
        not isinstance(value, list)
        or not value
        or any(not isinstance(style, str) or not style.strip() or style != style.strip() or len(style) > 64 for style in value)
    ):
        raise ValidationError('Enter a nonempty list of style names, each at most 64 characters.')
    if len(set(value)) != len(value):
        raise ValidationError('Style names must be unique.')


class ProductVariant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    category = models.CharField(max_length=64)
    styles = models.JSONField(validators=[validate_catalog_styles])
    width_m = models.DecimalField(max_digits=9, decimal_places=4, validators=[MinValueValidator(Decimal('0.0001'))])
    depth_m = models.DecimalField(max_digits=9, decimal_places=4, validators=[MinValueValidator(Decimal('0.0001'))])
    height_m = models.DecimalField(max_digits=9, decimal_places=4, validators=[MinValueValidator(Decimal('0.0001'))])
    demo_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal(0))])
    demo_currency = models.CharField(max_length=3, blank=True, validators=[RegexValidator(r'\A[A-Z]{3}\Z')])
    approved_model = models.ForeignKey(Asset, null=True, blank=True, on_delete=models.PROTECT, related_name='catalog_variants')

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(width_m__gt=0, depth_m__gt=0, height_m__gt=0), name='catalog_positive_dimensions'),
            models.CheckConstraint(
                condition=models.Q(demo_price__isnull=True, demo_currency='')
                | (models.Q(demo_price__isnull=False, demo_price__gte=0) & ~models.Q(demo_currency='')),
                name='catalog_valid_demo_price',
            ),
        ]

    def __str__(self) -> str:
        return self.name


class ProductSource(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variant = models.ForeignKey(ProductVariant, related_name='sources', on_delete=models.CASCADE)
    seller = models.CharField(max_length=255)
    product_url = models.URLField(max_length=2048, blank=True, validators=[RegexValidator(r'\Ahttps?://', 'Enter an HTTP or HTTPS URL.')])
    shop_contact = models.CharField(max_length=255, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=~models.Q(product_url='', shop_contact=''), name='catalog_source_has_contact'),
        ]

    def __str__(self) -> str:
        return self.seller


class SceneRevisionVariant(models.Model):
    revision = models.ForeignKey(SceneRevision, on_delete=models.CASCADE)
    variant = models.ForeignKey(ProductVariant, on_delete=models.PROTECT)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['revision', 'variant'], name='unique_revision_variant')]

    def __str__(self) -> str:
        return f'{self.revision_id}:{self.variant_id}'


class SceneObjectBinding(models.Model):
    scene = models.ForeignKey(Scene, on_delete=models.CASCADE, related_name='object_bindings')
    object_id = models.UUIDField()
    variant = models.ForeignKey(ProductVariant, on_delete=models.PROTECT)
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT)
    category = models.CharField(max_length=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['scene', 'object_id'], name='unique_scene_object_binding')]

    def __str__(self) -> str:
        return str(self.object_id)


class Template(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    revision = models.ForeignKey(SceneRevision, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    style = models.CharField(max_length=64)
    room_type = models.CharField(max_length=64)

    def __str__(self) -> str:
        return self.title


class SharePublication(models.Model):
    token = models.CharField(max_length=64, primary_key=True, editable=False)
    revision = models.ForeignKey(SceneRevision, on_delete=models.CASCADE)
    kind = models.CharField(max_length=8)
    title = models.CharField(max_length=255)
    style = models.CharField(max_length=64, blank=True)
    room_type = models.CharField(max_length=64, blank=True)
    products = models.JSONField()
    revoked_at = models.DateTimeField(null=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True, editable=False)

    def __str__(self) -> str:
        return self.title


class Cart(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    revision = models.PositiveIntegerField(default=1)
    closed_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['owner'], condition=models.Q(closed_at__isnull=True), name='one_active_demo_cart')]

    def __str__(self) -> str:
        return str(self.pk)


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, related_name='items', on_delete=models.CASCADE)
    variant = models.ForeignKey(ProductVariant, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['cart', 'variant'], name='one_cart_line_per_variant'),
            models.CheckConstraint(condition=models.Q(quantity__gte=1), name='positive_cart_quantity'),
        ]

    def __str__(self) -> str:
        return f'{self.cart_id}:{self.variant_id}'


class MockCheckout(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cart = models.OneToOneField(Cart, on_delete=models.CASCADE)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    attempt_key = models.CharField(max_length=128)
    reviewed_version = models.CharField(max_length=64)
    snapshot = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['owner', 'attempt_key'], name='one_demo_confirmation_per_attempt')]

    def __str__(self) -> str:
        return str(self.pk)
