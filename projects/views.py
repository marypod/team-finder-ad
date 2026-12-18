import json
from http import HTTPStatus
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from team_finder.constants import (
    MAX_LENGTH_SKILL_NAME,
    PROJECTS_PER_PAGE,
    SKILLS_AUTOCOMPLETE_LIMIT,
)
from team_finder.pagination import paginate_queryset

from .forms import ProjectForm
from .models import Project, Skill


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
    projects = Project.objects.select_related("owner").prefetch_related(
        "participants", "skills"
    )
    if active_skill:
        projects = projects.filter(skills__name=active_skill).distinct()

    all_skills = Skill.objects.values_list("name", flat=True)
    page_obj = paginate_queryset(projects, request.GET.get("page"), PROJECTS_PER_PAGE)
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
    if form.is_valid():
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
    """Edit an existing project (owner only)."""
    project = get_object_or_404(Project, id=project_id)
    if project.owner != request.user:
        return HttpResponseForbidden("Недостаточно прав для редактирования проекта.")

    form = ProjectForm(request.POST or None, instance=project)
    if form.is_valid():
        form.save()
        return redirect("projects:detail", project_id=project.id)

    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": True},
    )


@login_required
@require_POST
def project_complete(request, project_id: int):
    """Close an open project if requested by its owner."""
    project = get_object_or_404(Project, id=project_id)
    if project.owner != request.user:
        return JsonResponse(
            {
                "status": "error",
                "detail": "Закрыть проект может только его автор.",
            },
            status=HTTPStatus.FORBIDDEN,
        )
    if project.status != Project.STATUS_OPEN:
        return JsonResponse(
            {"status": "error", "detail": "Проект уже закрыт."},
            status=HTTPStatus.BAD_REQUEST,
        )

    project.status = Project.STATUS_CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": Project.STATUS_CLOSED})


@login_required
@require_POST
def project_toggle_participate(request, project_id: int):
    """Join or leave a project for the authenticated user."""
    project = get_object_or_404(Project, id=project_id)
    was_participant = project.participants.filter(id=request.user.id).exists()
    if was_participant:
        project.participants.remove(request.user)
    else:
        project.participants.add(request.user)

    return JsonResponse({"status": "ok", "participant": not was_participant})


@require_GET
def skills_autocomplete(request):
    """Return top 10 alphabetical skills whose names start with query q."""
    q = request.GET.get("q", "").strip()
    skills = (
        Skill.objects.filter(name__istartswith=q)
        .values("id", "name")[:SKILLS_AUTOCOMPLETE_LIMIT]
    )
    return JsonResponse(list(skills), safe=False)


@login_required
@require_POST
def project_skill_add(request, project_id: int):
    """Attach an existing or newly created skill to a project."""
    project = get_object_or_404(Project, id=project_id)
    if project.owner != request.user:
        return JsonResponse(
            {
                "status": "error",
                "detail": "Добавлять навыки может только автор проекта.",
            },
            status=HTTPStatus.FORBIDDEN,
        )

    payload = _parse_payload(request)
    skill_id = payload.get("skill_id")
    raw_name = payload.get("name")

    if skill_id is not None and str(skill_id).strip() != "":
        try:
            skill_pk = int(skill_id)
        except (TypeError, ValueError):
            return JsonResponse(
                {
                    "status": "error",
                    "detail": "Некорректный skill_id.",
                },
                status=HTTPStatus.BAD_REQUEST,
            )
        skill = get_object_or_404(Skill, id=skill_pk)
        created = False
    elif raw_name is not None:
        name = str(raw_name).strip()
        if not name or len(name) > MAX_LENGTH_SKILL_NAME:
            return JsonResponse(
                {
                    "status": "error",
                    "detail": "Некорректное название навыка.",
                },
                status=HTTPStatus.BAD_REQUEST,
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
            {"status": "error", "detail": "Передайте skill_id или name."},
            status=HTTPStatus.BAD_REQUEST,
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


@login_required
@require_POST
def project_skill_remove(request, project_id: int, skill_id: int):
    """Detach a skill from a project without deleting the skill record."""
    project = get_object_or_404(Project, id=project_id)
    if project.owner != request.user:
        return JsonResponse(
            {
                "status": "error",
                "detail": "Удалять навыки может только автор проекта.",
            },
            status=HTTPStatus.FORBIDDEN,
        )

    skill = get_object_or_404(Skill, id=skill_id)
    if not project.skills.filter(id=skill.id).exists():
        return JsonResponse(
            {"status": "error", "detail": "Навык не найден у проекта."},
            status=HTTPStatus.NOT_FOUND,
        )

    project.skills.remove(skill)
    return JsonResponse({"status": "ok"})
