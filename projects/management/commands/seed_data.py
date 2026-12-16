from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from projects.models import Project, Skill

User = get_user_model()


class Command(BaseCommand):
    """Populate database with demo users, skills, and projects."""

    help = "Create sample users, skills, and projects for TeamFinder"

    def handle(self, *args, **options):
        admin, admin_created = User.objects.get_or_create(
            email="admin@teamfinder.local",
            defaults={
                "name": "Админ",
                "surname": "Платформы",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if admin_created:
            admin.set_password("admin12345")
            admin.save()

        users_spec = [
            {
                "email": "maria@yandex.ru",
                "password": "password",
                "name": "Мария",
                "surname": "Соколова",
                "phone": "+79001112233",
                "github_url": "https://github.com/maria-sokolova",
                "about": "Backend-разработчик на Python и Django.",
            },
            {
                "email": "alex@yandex.ru",
                "password": "password",
                "name": "Алексей",
                "surname": "Волков",
                "phone": "+79002223344",
                "github_url": "https://github.com/alex-volkov",
                "about": "Frontend-разработчик, делаю интерфейсы на React и JS.",
            },
            {
                "email": "elena@yandex.ru",
                "password": "password",
                "name": "Елена",
                "surname": "Морозова",
                "phone": "+79003334455",
                "github_url": "https://github.com/elena-morozova",
                "about": "Fullstack-разработчик, интересуюсь аналитикой и PostgreSQL.",
            },
        ]

        users_by_email = {}
        for item in users_spec:
            user, created = User.objects.get_or_create(
                email=item["email"],
                defaults={
                    "name": item["name"],
                    "surname": item["surname"],
                    "phone": item["phone"],
                    "github_url": item["github_url"],
                    "about": item["about"],
                },
            )
            if created:
                user.set_password(item["password"])
                user.save()
            users_by_email[item["email"]] = user

        skill_names = [
            "Python",
            "Django",
            "PostgreSQL",
            "Docker",
            "JavaScript",
            "React",
            "HTML/CSS",
        ]
        skills = {
            name: Skill.objects.get_or_create(name=name)[0]
            for name in skill_names
        }

        projects_spec = [
            {
                "name": "Трекер привычек HabitFlow",
                "description": (
                    "Веб-приложение для ежедневного отслеживания полезных "
                    "привычек с аналитикой прогресса и напоминаниями."
                ),
                "owner": users_by_email["maria@yandex.ru"],
                "github_url": "https://github.com/teamfinder-demo/habitflow",
                "status": Project.STATUS_OPEN,
                "skills": ["Python", "Django", "PostgreSQL"],
                "participants": ["maria@yandex.ru", "alex@yandex.ru"],
            },
            {
                "name": "Доска задач для студенческих команд",
                "description": (
                    "Канбан-доска с ролями участников, дедлайнами и "
                    "уведомлениями для совместной работы над учебными проектами."
                ),
                "owner": users_by_email["alex@yandex.ru"],
                "github_url": "https://github.com/teamfinder-demo/stud-board",
                "status": Project.STATUS_OPEN,
                "skills": ["JavaScript", "React", "HTML/CSS"],
                "participants": ["alex@yandex.ru", "elena@yandex.ru"],
            },
            {
                "name": "Сервис подбора менторов DevBridge",
                "description": (
                    "Платформа для поиска наставников по стеку технологий, "
                    "ревью кода и планирования созвонов."
                ),
                "owner": users_by_email["elena@yandex.ru"],
                "github_url": "https://github.com/teamfinder-demo/devbridge",
                "status": Project.STATUS_OPEN,
                "skills": ["Python", "Django", "Docker", "PostgreSQL"],
                "participants": ["elena@yandex.ru", "maria@yandex.ru"],
            },
            {
                "name": "Мини-чат для локальной сети",
                "description": (
                    "Завершённый прототип быстрого мессенджера с каналами и "
                    "обменом файлами."
                ),
                "owner": users_by_email["maria@yandex.ru"],
                "github_url": "https://github.com/teamfinder-demo/lan-chat",
                "status": Project.STATUS_CLOSED,
                "skills": ["Python", "JavaScript"],
                "participants": ["maria@yandex.ru"],
            },
        ]

        for p_item in projects_spec:
            project, _ = Project.objects.get_or_create(
                name=p_item["name"],
                owner=p_item["owner"],
                defaults={
                    "description": p_item["description"],
                    "github_url": p_item["github_url"],
                    "status": p_item["status"],
                },
            )
            project.skills.set([skills[s] for s in p_item["skills"]])
            project.participants.set(
                [users_by_email[email] for email in p_item["participants"]]
            )

        self.stdout.write(
            self.style.SUCCESS("Тестовые пользователи и проекты успешно созданы.")
        )
