import json

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Project, Skill

User = get_user_model()


class ProjectAndSkillTests(TestCase):
    """Tests for projects CRUD, permissions, participation, skills, and filtering."""

    def setUp(self):
        self.owner = User.objects.create_user(
            email="owner@example.com",
            password="password123",
            name="Олег",
            surname="Орлов",
        )
        self.other = User.objects.create_user(
            email="other@example.com",
            password="password123",
            name="Нина",
            surname="Новикова",
        )

    def test_home_redirects_to_projects_list(self):
        resp = self.client.get("/")
        self.assertRedirects(resp, reverse("projects:list"))

    def test_create_edit_and_complete_project(self):
        # Anonymous cannot create
        anon_resp = self.client.get(reverse("projects:create"))
        self.assertEqual(anon_resp.status_code, 302)

        self.client.force_login(self.owner)
        create_resp = self.client.post(
            reverse("projects:create"),
            {
                "name": "TeamFinder Bot",
                "description": "Telegram bot for teams",
                "github_url": "https://github.com/example/teamfinder-bot",
                "status": "open",
            },
        )
        project = Project.objects.get(name="TeamFinder Bot")
        self.assertRedirects(
            create_resp, reverse("projects:detail", args=[project.id])
        )
        self.assertEqual(project.owner, self.owner)
        self.assertIn(self.owner, project.participants.all())

        # Non-owner cannot edit
        self.client.force_login(self.other)
        forbidden_edit = self.client.get(
            reverse("projects:edit", args=[project.id])
        )
        self.assertEqual(forbidden_edit.status_code, 403)

        # Owner can edit
        self.client.force_login(self.owner)
        edit_resp = self.client.post(
            reverse("projects:edit", args=[project.id]),
            {
                "name": "TeamFinder Bot v2",
                "description": "Updated",
                "github_url": "https://github.com/example/teamfinder-bot",
                "status": "open",
            },
        )
        self.assertRedirects(
            edit_resp, reverse("projects:detail", args=[project.id])
        )
        project.refresh_from_db()
        self.assertEqual(project.name, "TeamFinder Bot v2")

        # Complete project
        complete_resp = self.client.post(
            reverse("projects:complete", args=[project.id])
        )
        self.assertEqual(complete_resp.status_code, 200)
        self.assertEqual(
            complete_resp.json(),
            {"status": "ok", "project_status": "closed"},
        )
        project.refresh_from_db()
        self.assertEqual(project.status, "closed")

    def test_toggle_participate(self):
        project = Project.objects.create(
            name="Open Project",
            owner=self.owner,
            status="open",
        )
        anon_resp = self.client.post(
            reverse("projects:toggle_participate", args=[project.id])
        )
        self.assertEqual(anon_resp.status_code, 401)

        self.client.force_login(self.other)
        join_resp = self.client.post(
            reverse("projects:toggle_participate", args=[project.id])
        )
        self.assertEqual(join_resp.status_code, 200)
        self.assertEqual(
            join_resp.json(), {"status": "ok", "participant": True}
        )
        self.assertTrue(
            project.participants.filter(id=self.other.id).exists()
        )

        leave_resp = self.client.post(
            reverse("projects:toggle_participate", args=[project.id])
        )
        self.assertEqual(leave_resp.status_code, 200)
        self.assertEqual(
            leave_resp.json(), {"status": "ok", "participant": False}
        )
        self.assertFalse(
            project.participants.filter(id=self.other.id).exists()
        )

    def test_skills_autocomplete_add_remove_and_filter(self):
        project = Project.objects.create(
            name="Django App",
            owner=self.owner,
            status="open",
        )
        other_project = Project.objects.create(
            name="Go App",
            owner=self.other,
            status="open",
        )
        go_skill = Skill.objects.create(name="Go")
        other_project.skills.add(go_skill)

        # Autocomplete returns top 10 alphabetical matching prefix
        for idx in range(12):
            Skill.objects.create(name=f"PyTest{idx:02d}")

        ac_resp = self.client.get(
            reverse("projects:skills_autocomplete") + "?q=Py"
        )
        self.assertEqual(ac_resp.status_code, 200)
        ac_data = ac_resp.json()
        self.assertEqual(len(ac_data), 10)
        self.assertEqual(ac_data[0]["name"], "PyTest00")

        # Non-owner cannot add skill
        self.client.force_login(self.other)
        forbidden_add = self.client.post(
            reverse("projects:skill_add", args=[project.id]),
            data=json.dumps({"name": "Django"}),
            content_type="application/json",
        )
        self.assertEqual(forbidden_add.status_code, 403)

        # Owner adds new skill by name
        self.client.force_login(self.owner)
        add_new = self.client.post(
            reverse("projects:skill_add", args=[project.id]),
            data=json.dumps({"name": "Django"}),
            content_type="application/json",
        )
        self.assertEqual(add_new.status_code, 200)
        add_new_data = add_new.json()
        self.assertTrue(add_new_data["created"])
        self.assertTrue(add_new_data["added"])

        # Adding same skill again reports added=False
        add_dup = self.client.post(
            reverse("projects:skill_add", args=[project.id]),
            data=json.dumps({"skill_id": add_new_data["skill_id"]}),
            content_type="application/json",
        )
        self.assertEqual(add_dup.status_code, 200)
        self.assertFalse(add_dup.json()["created"])
        self.assertFalse(add_dup.json()["added"])

        # Filter project list by skill
        list_resp = self.client.get(
            reverse("projects:list") + "?skill=Django"
        )
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(list(list_resp.context["projects"]), [project])
        self.assertEqual(list_resp.context["active_skill"], "Django")

        # Remove skill from project (Skill stays in DB)
        remove_resp = self.client.post(
            reverse(
                "projects:skill_remove",
                args=[project.id, add_new_data["skill_id"]],
            )
        )
        self.assertEqual(remove_resp.status_code, 200)
        self.assertFalse(
            project.skills.filter(id=add_new_data["skill_id"]).exists()
        )
        self.assertTrue(
            Skill.objects.filter(id=add_new_data["skill_id"]).exists()
        )

    def test_project_list_pagination(self):
        for i in range(15):
            Project.objects.create(
                name=f"Project {i}",
                owner=self.owner,
                status="open",
            )

        resp_p1 = self.client.get(reverse("projects:list"))
        self.assertEqual(len(resp_p1.context["page_obj"]), 12)

        resp_p2 = self.client.get(reverse("projects:list") + "?page=2")
        self.assertEqual(len(resp_p2.context["page_obj"]), 3)

    def test_seed_data_command_and_rendered_pages(self):
        call_command("seed_data")
        call_command("seed_data")  # idempotent

        self.assertTrue(User.objects.filter(email="maria@yandex.ru").exists())
        self.assertGreaterEqual(Project.objects.count(), 4)

        for url in [
            reverse("projects:list"),
            reverse("users:list"),
            reverse("users:login"),
            reverse("users:register"),
            reverse("users:detail", args=[self.owner.id]),
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)

        project = Project.objects.first()
        detail_resp = self.client.get(
            reverse("projects:detail", args=[project.id])
        )
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, project.name)
