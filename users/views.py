from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import EditProfileForm, LoginForm, RegisterForm
from .models import User

USERS_PER_PAGE = 12


def user_list(request):
    """Display paginated list of registered users (newest first)."""
    participants = User.objects.order_by("-id")
    paginator = Paginator(participants, USERS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "users/participants.html",
        {
            "participants": participants,
            "page_obj": page_obj,
            "query_prefix": "",
        },
    )


def user_detail(request, user_id: int):
    """Display public user profile and their owned projects."""
    profile_user = get_object_or_404(
        User.objects.prefetch_related("owned_projects__participants"),
        id=user_id,
    )
    return render(request, "users/user-details.html", {"user": profile_user})


def register_view(request):
    """Register a new user, authenticate them, and redirect to project list."""
    if request.user.is_authenticated:
        return redirect("projects:list")

    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("projects:list")

    return render(request, "users/register.html", {"form": form})


def login_view(request):
    """Authenticate user by email and password."""
    if request.user.is_authenticated:
        return redirect("projects:list")

    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        password = form.cleaned_data["password"]
        user = authenticate(request, email=email, password=password)
        if user is None:
            user = authenticate(
                request,
                email=form.cleaned_data["email"].strip(),
                password=password,
            )
        if user is not None:
            login(request, user)
            next_url = request.GET.get("next")
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}
            ):
                return redirect(next_url)
            return redirect("projects:list")
        form.add_error(None, "Неверный имейл или пароль")

    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    """Log out current user and redirect to project list."""
    logout(request)
    return redirect("projects:list")


@login_required
def edit_profile_view(request):
    """Edit profile fields of the authenticated user."""
    form = EditProfileForm(
        request.POST or None,
        request.FILES or None,
        instance=request.user,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("users:detail", user_id=request.user.id)

    return render(
        request,
        "users/edit_profile.html",
        {"form": form, "user": request.user},
    )


@login_required
def change_password_view(request):
    """Change password for the authenticated user."""
    form = PasswordChangeForm(user=request.user, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        return redirect("users:detail", user_id=request.user.id)

    return render(request, "users/change_password.html", {"form": form})
