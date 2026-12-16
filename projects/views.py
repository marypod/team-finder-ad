import json
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from .forms import ProjectForm
from .models import Project, Skill

PROJECTS_PER_PAGE = 12


def _parse_payload(request) -> dict:
    """Parse JSON body or fallback to form-encoded POST data."""
    if request.body:
        try:
            data = json.loads(request.body.decode("utf-8"))
            if isinstance(data, dict):
                return data
        except (ValueError, UnicodeDecodeError):
            pass
    return request.POST


def project_list(request):
    """Display paginated project list with optional skill filtering."""
    active_skill = request.GET.get("skill", "").strip()
    projects = (
        Project.objects.select_related("owner")
        .prefetch_related("participants", "skills")
        .order_by("-created_at", "-id")
    )
    if active_skill:
        projects = projects.filter(skills__name=active_skill).distinct()

    all_skills = Skill.objects.order_by("name").values_list("name", flat=True)
    paginator = Paginator(projects, PROJECTS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))
    query_prefix = f"{urlencode({'skill': active_skill})}&" if active_skill else ""

    return render(
        request,
        "projects/project_list.html",
        {
            "projects": projects,
            "page_obj": page_obj,
            "all_skills": all_skills,
            "active_skill": active_skill,
            "query_prefix": query_prefix,
        },
    )


def project_detail(request, project_id: int):
    """Display project details, required skills, and participants."""
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related(
            "participants", "skills"
        ),
        id=project_id,
    )
    return render(request, "projects/project-details.html", {"project": project})


@login_required
def project_create(request):
    """Create a new project and add the author as a participant."""
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        project.participants.add(request.user)
        return redirect("projects:detail", project_id=project.id)

    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": False},
    )


@login_required
def project_edit(request, project_id: int):
    """Edit an existing project (owner or staff only)."""
    project = get_object_or_404(Project, id=project_id)
    if project.owner != request.user and not request.user.is_staff:
        return HttpResponseForbidden("Недостаточно прав для редактирования проекта.")

    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("projects:detail", project_id=project.id)

    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": True},
    )


@require_POST
def project_complete(request, project_id: int):
    """Close an open project if requested by its owner."""
    if not request.user.is_authenticated:
        return JsonResponse(
            {"status": "error", "detail": "Требуется авторизация."}, status=401
        )

    project = get_object_or_404(Project, id=project_id)
    if project.owner != request.user:
        return JsonResponse(
            {"status": "error", "detail": "Доступ запрещён."}, status=403
        )
    if project.status != Project.STATUS_OPEN:
        return JsonResponse(
            {"status": "error", "detail": "Проект уже закрыт."}, status=400
        )

    project.status = Project.STATUS_CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": Project.STATUS_CLOSED})


@require_POST
def project_toggle_participate(request, project_id: int):
    """Join or leave a project for the authenticated user."""
    if not request.user.is_authenticated:
        return JsonResponse(
            {"status": "error", "detail": "Требуется авторизация."}, status=401
        )

    project = get_object_or_404(Project, id=project_id)
    if project.participants.filter(id=request.user.id).exists():
        project.participants.remove(request.user)
        is_participant = False
    else:
        project.participants.add(request.user)
        is_participant = True

    return JsonResponse({"status": "ok", "participant": is_participant})


@require_GET
def skills_autocomplete(request):
    """Return top 10 alphabetical skills whose names start with query q."""
    q = request.GET.get("q", "").strip()
    skills = (
        Skill.objects.filter(name__istartswith=q)
        .order_by("name")
        .values("id", "name")[:10]
    )
    return JsonResponse(list(skills), safe=False)


@require_POST
def project_skill_add(request, project_id: int):
    """Attach an existing or newly created skill to a project."""
    if not request.user.is_authenticated:
        return JsonResponse(
            {"status": "error", "detail": "Требуется авторизация."}, status=401
        )

    project = get_object_or_404(Project, id=project_id)
    if project.owner != request.user:
        return JsonResponse(
            {"status": "error", "detail": "Доступ запрещён."}, status=403
        )

    payload = _parse_payload(request)
    skill_id = payload.get("skill_id")
    raw_name = payload.get("name")

    if skill_id is not None and str(skill_id).strip() != "":
        try:
            skill_pk = int(skill_id)
        except (TypeError, ValueError):
            return JsonResponse(
                {"status": "error", "detail": "Некорректный skill_id."}, status=400
            )
        skill = get_object_or_404(Skill, id=skill_pk)
        created = False
    elif raw_name is not None:
        name = str(raw_name).strip()
        if not name or len(name) > 124:
            return JsonResponse(
                {"status": "error", "detail": "Некорректное название навыка."},
                status=400,
            )
        existing = Skill.objects.filter(name__iexact=name).first()
        if existing is not None:
            skill = existing
            created = False
        else:
            skill = Skill.objects.create(name=name)
            created = True
    else:
        return JsonResponse(
            {"status": "error", "detail": "Передайте skill_id или name."}, status=400
        )

    added = not project.skills.filter(id=skill.id).exists()
    if added:
        project.skills.add(skill)

    return JsonResponse(
        {
            "id": skill.id,
            "name": skill.name,
            "skill_id": skill.id,
            "created": created,
            "added": added,
        }
    )


@require_POST
def project_skill_remove(request, project_id: int, skill_id: int):
    """Detach a skill from a project without deleting the skill record."""
    if not request.user.is_authenticated:
        return JsonResponse(
            {"status": "error", "detail": "Требуется авторизация."}, status=401
        )

    project = get_object_or_404(Project, id=project_id)
    if project.owner != request.user:
        return JsonResponse(
            {"status": "error", "detail": "Доступ запрещён."}, status=403
        )

    skill = get_object_or_404(Skill, id=skill_id)
    if not project.skills.filter(id=skill.id).exists():
        return JsonResponse(
            {"status": "error", "detail": "Навык не найден у проекта."}, status=404
        )

    project.skills.remove(skill)
    return JsonResponse({"status": "ok"})
