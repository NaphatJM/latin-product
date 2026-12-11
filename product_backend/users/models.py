from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Project user model.

    Swapping AUTH_USER_MODEL after the first migration is a painful data migration,
    so the project starts with its own model. Add fields here.
    """


class ExternalIdentity(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='external_identities')
    issuer = models.CharField(max_length=255)
    subject = models.CharField(max_length=255)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['issuer', 'subject'], name='unique_external_identity')]

    def __str__(self) -> str:
        return f'{self.issuer}: {self.subject}'


class LoginAttempt(models.Model):
    state = models.CharField(max_length=64, unique=True)
    session_key = models.CharField(max_length=40)
    nonce = models.CharField(max_length=64)
    verifier = models.CharField(max_length=128)
    created_at = models.FloatField()

    def __str__(self) -> str:
        return 'Login attempt'
