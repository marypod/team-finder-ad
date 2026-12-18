from django.conf import settings
from django.db import models

from team_finder.constants import (
    MAX_LENGTH_PROJECT_NAME,
    MAX_LENGTH_SKILL_NAME,
)


class Skill(models.Model):
    """Required project skill tag."""

    name = models.CharField(
        "Название навыка",
        max_length=MAX_LENGTH_SKILL_NAME,
        unique=True,
    )

    class Meta:
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Project(models.Model):
    """Pet project looking for team members."""

    STATUS_OPEN = "open"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Открыт"),
        (STATUS_CLOSED, "Закрыт"),
    ]

    name = models.CharField(
        "Название проекта",
        max_length=MAX_LENGTH_PROJECT_NAME,
    )
    description = models.TextField("Описание проекта", blank=True, default="")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_projects",
        verbose_name="Автор проекта",
    )
    created_at = models.DateTimeField(
        "Дата создания",
        auto_now_add=True,
    )
    github_url = models.URLField("Ссылка на GitHub", blank=True, default="")
    status = models.CharField(
        "Статус проекта",
        max_length=max(len(code) for code, _ in STATUS_CHOICES),
        choices=STATUS_CHOICES,
        default=STATUS_OPEN,
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="participated_projects",
        blank=True,
        verbose_name="Участники проекта",
    )
    skills = models.ManyToManyField(
        Skill,
        related_name="projects",
        blank=True,
        verbose_name="Необходимые навыки",
    )

    class Meta:
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"
        ordering = ["-created_at", "name"]

    def __str__(self) -> str:
        return self.name
