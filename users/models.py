from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models

from team_finder.constants import (
    MAX_LENGTH_USER_ABOUT,
    MAX_LENGTH_USER_NAME,
    MAX_LENGTH_USER_PHONE,
    MAX_LENGTH_USER_SURNAME,
)

from .utils import generate_avatar_file


class UserManager(BaseUserManager):
    """Custom manager for User authenticating via email."""

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        if not email:
            raise ValueError("Email обязателен.")

        email = self.normalize_email(email)
        extra_fields.setdefault("is_active", True)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Platform user identified by email."""

    email = models.EmailField("Email", unique=True)
    name = models.CharField("Имя", max_length=MAX_LENGTH_USER_NAME)
    surname = models.CharField("Фамилия", max_length=MAX_LENGTH_USER_SURNAME)
    avatar = models.ImageField("Аватар", upload_to="avatars/")
    phone = models.CharField(
        "Телефон",
        max_length=MAX_LENGTH_USER_PHONE,
        unique=True,
        null=True,
        blank=True,
    )
    github_url = models.URLField("Ссылка на GitHub", blank=True, default="")
    about = models.TextField(
        "О себе",
        max_length=MAX_LENGTH_USER_ABOUT,
        blank=True,
        default="",
    )
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Администратор", default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ["surname", "name", "email"]

    def save(self, *args, **kwargs):
        if not self.avatar:
            avatar_file = generate_avatar_file(self.name, self.email)
            self.avatar.save(avatar_file.name, avatar_file, save=False)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name} {self.surname} ({self.email})"
