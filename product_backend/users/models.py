from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Project user model.

    Swapping AUTH_USER_MODEL after the first migration is a painful data migration,
    so the project starts with its own model. Add fields here.
    """
