from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    class Role(models.TextChoices):

        ADMIN = "ADMIN", "Administrator"

        ANALYST = "ANALYST", "Financial Analyst"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.ANALYST
    )

    def __str__(self):
        return f"{self.username} - {self.role}"