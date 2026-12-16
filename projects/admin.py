from django.contrib import admin

from .models import Project, Skill


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    """Admin configuration for Skill model."""

    list_display = ("id", "name")
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    """Admin configuration for Project model."""

    list_display = ("id", "name", "owner", "status", "created_at")
    list_filter = ("status", "created_at", "skills")
    search_fields = ("name", "description", "owner__email", "owner__name")
    filter_horizontal = ("participants", "skills")
    ordering = ("-created_at", "-id")
