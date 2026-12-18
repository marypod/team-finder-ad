from django import forms

from team_finder.validators import validate_github_url

from .models import Project


class ProjectForm(forms.ModelForm):
    """Form for creating and editing a project."""

    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")

    def clean_github_url(self) -> str:
        return validate_github_url(self.cleaned_data.get("github_url", ""))
