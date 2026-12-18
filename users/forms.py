from django import forms

from team_finder.constants import (
    MAX_LENGTH_USER_PHONE,
    USER_PASSWORD_MIN_LENGTH,
)
from team_finder.validators import validate_github_url

from .models import User
from .validators import normalize_and_validate_phone


class RegisterForm(forms.ModelForm):
    """User registration form."""

    password = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput,
        min_length=USER_PASSWORD_MIN_LENGTH,
    )

    class Meta:
        model = User
        fields = ("name", "surname", "email")

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует.")
        return email


class LoginForm(forms.Form):
    """Email and password authentication form."""

    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)


class EditProfileForm(forms.ModelForm):
    """Profile editing form for the current user."""

    phone = forms.CharField(label="Телефон", max_length=MAX_LENGTH_USER_PHONE, required=True)
    avatar = forms.ImageField(
        label="Аватар",
        required=False,
        widget=forms.FileInput,
    )

    class Meta:
        model = User
        fields = ("name", "surname", "avatar", "about", "phone", "github_url")

    def clean_phone(self) -> str:
        normalized = normalize_and_validate_phone(self.cleaned_data.get("phone", ""))
        qs = User.objects.filter(phone=normalized)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError(
                "Пользователь с таким номером телефона уже существует."
            )
        return normalized

    def clean_github_url(self) -> str:
        return validate_github_url(self.cleaned_data.get("github_url", ""))
