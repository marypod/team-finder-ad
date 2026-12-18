from django.test import TestCase
from django.urls import reverse

from .models import User


class UserModelAndAuthTests(TestCase):
    """Tests for custom User model, avatar generation, auth, and profile editing."""

    def test_avatar_generated_on_user_creation(self):
        user = User.objects.create_user(
            email="maria@yandex.ru",
            password="password123",
            name="Мария",
            surname="Иванова",
        )
        self.assertTrue(bool(user.avatar))
        self.assertTrue(user.avatar.name.endswith(".png"))

    def test_register_creates_user_logs_in_and_redirects(self):
        response = self.client.post(
            reverse("users:register"),
            {
                "name": "Алексей",
                "surname": "Петров",
                "email": "alex@example.com",
                "password": "secretpassword",
            },
        )
        self.assertRedirects(response, reverse("projects:list"))
        user = User.objects.get(email="alex@example.com")
        self.assertEqual(user.name, "Алексей")
        self.assertTrue(user.avatar)
        self.assertTrue("_auth_user_id" in self.client.session)

        self.client.logout()
        relogin_resp = self.client.post(
            reverse("users:login"),
            {"email": "alex@example.com", "password": "secretpassword"},
        )
        self.assertRedirects(relogin_resp, reverse("projects:list"))

    def test_login_valid_and_invalid_credentials(self):
        User.objects.create_user(
            email="user@example.com",
            password="correct_password",
            name="Иван",
            surname="Сидоров",
        )

        bad_resp = self.client.post(
            reverse("users:login"),
            {"email": "user@example.com", "password": "wrong"},
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, "Неверный имейл или пароль")

        ok_resp = self.client.post(
            reverse("users:login"),
            {"email": "user@example.com", "password": "correct_password"},
        )
        self.assertRedirects(ok_resp, reverse("projects:list"))

    def test_edit_profile_phone_normalization_and_uniqueness(self):
        user1 = User.objects.create_user(
            email="u1@example.com",
            password="password123",
            name="Анна",
            surname="Смирнова",
            phone="+79991112233",
        )
        user2 = User.objects.create_user(
            email="u2@example.com",
            password="password123",
            name="Борис",
            surname="Кузнецов",
        )
        self.client.force_login(user2)

        dup_resp = self.client.post(
            reverse("users:edit_profile"),
            {
                "name": "Борис",
                "surname": "Кузнецов",
                "about": "Backend dev",
                "phone": "89991112233",
                "github_url": "https://github.com/boris",
            },
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertIn("phone", dup_resp.context["form"].errors)

        bad_git_resp = self.client.post(
            reverse("users:edit_profile"),
            {
                "name": "Борис",
                "surname": "Кузнецов",
                "about": "Backend dev",
                "phone": "89994445566",
                "github_url": "https://gitlab.com/boris",
            },
        )
        self.assertEqual(bad_git_resp.status_code, 200)
        self.assertIn("github_url", bad_git_resp.context["form"].errors)

        ok_resp = self.client.post(
            reverse("users:edit_profile"),
            {
                "name": "Борис",
                "surname": "Кузнецов",
                "about": "Backend dev",
                "phone": "89994445566",
                "github_url": "https://github.com/boris",
            },
        )
        self.assertRedirects(ok_resp, reverse("users:detail", args=[user2.id]))
        user2.refresh_from_db()
        self.assertEqual(user2.phone, "+79994445566")
        self.assertNotEqual(user1.phone, user2.phone)

    def test_change_password_and_logout(self):
        user = User.objects.create_user(
            email="pw@example.com",
            password="oldpassword123",
            name="Елена",
            surname="Волкова",
        )
        self.client.force_login(user)

        resp = self.client.post(
            reverse("users:change_password"),
            {
                "old_password": "oldpassword123",
                "new_password1": "newpassword456",
                "new_password2": "newpassword456",
            },
        )
        self.assertRedirects(resp, reverse("users:detail", args=[user.id]))
        user.refresh_from_db()
        self.assertTrue(user.check_password("newpassword456"))

        logout_resp = self.client.get(reverse("users:logout"))
        self.assertRedirects(logout_resp, reverse("projects:list"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_users_list_pagination(self):
        for i in range(15):
            User.objects.create_user(
                email=f"user{i}@example.com",
                password="password123",
                name=f"Name{i}",
                surname=f"Surname{i}",
            )

        resp_p1 = self.client.get(reverse("users:list"))
        self.assertEqual(resp_p1.status_code, 200)
        self.assertEqual(len(resp_p1.context["page_obj"]), 12)

        resp_p2 = self.client.get(reverse("users:list") + "?page=2")
        self.assertEqual(resp_p2.status_code, 200)
        self.assertEqual(len(resp_p2.context["page_obj"]), 3)
