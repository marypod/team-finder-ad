# TeamFinder (Вариант 3 — навыки проектов и фильтрация по навыкам)

Веб-приложение на Django для поиска команды в Pet-проекты.

## Реализованный вариант и особенности реализации

Выполнен **Вариант 3**: управление необходимыми навыками проектов (автодополнение, добавление существующих и создание новых навыков, удаление без перезагрузки страницы) и фильтрация списка проектов по навыкам (`?skill=<Название>`).

### Уточнения по реализации для ревьюера

1. **`Project.skills` как `ManyToManyField`**: в тексте рекомендаций поле `skills` описано как внешний ключ, но шаблон `templates_var3/projects/project-details.html` (`project.skills.all`) и `static/js/skills.js` предполагают несколько навыков у одного проекта. Поэтому реализована связь `ManyToManyField(Skill, related_name="projects", blank=True)`.
2. **`User.phone` при регистрации и редактировании**: форма регистрации запрашивает только `name`, `surname`, `email`, `password`, поэтому в модели `phone` допускает `NULL` до заполнения профиля (`null=True, blank=True, unique=True`). При редактировании профиля поле обязательно, проверяется формат `8XXXXXXXXXX` / `+7XXXXXXXXXX`, номер нормализуется к `+7XXXXXXXXXX` и проверяется на уникальность.
3. **Формат JSON-ответа `/projects/<id>/skills/add/`**: возвращаются одновременно `id`, `name` (требуются фронтенду в `static/js/skills.js`) и `skill_id`, `created`, `added` (согласно спецификации).
4. **Маршруты списка проектов**: основной адрес `/projects/list/`, также настроен редирект с `/` и `/project/list/` на `/projects/list/`.
5. **Сортировка пользователей на `/users/list/`**: пользователи отсортированы по убыванию `id` (новые сверху) в соответствии с чек-листом сдачи проекта.

---

## Быстрый запуск через Docker Compose

1. Создайте `.env` на основе `.env_example` (укажите `TASK_VERSION=3`):

   ```bash
   cp .env_example .env
   ```

2. Запустите PostgreSQL и Django в контейнерах:

   ```bash
   docker compose up --build -d
   ```

3. (Опционально) Заполните базу тестовыми пользователями, навыками и проектами:

   ```bash
   docker compose exec web python manage.py seed_data
   ```

Приложение будет доступно по адресу [http://localhost:8000](http://localhost:8000).

---

## Локальный запуск (с PostgreSQL)

1. Создайте и активируйте виртуальное окружение, установите зависимости:

   ```bash
   python -m venv venv
   # Windows (PowerShell):
   venv\Scripts\Activate.ps1
   # Linux/macOS:
   # source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Создайте `.env` из `.env_example`, укажите параметры вашей PostgreSQL (по умолчанию `POSTGRES_PORT=5436` под порт `5436:5432` в `docker-compose.yml`) и `TASK_VERSION=3`.

3. Если нужно поднять только PostgreSQL через Docker:

   ```bash
   docker compose up -d db
   ```

4. Примените миграции, загрузите тестовые данные и запустите сервер:

   ```bash
   python manage.py migrate
   python manage.py seed_data
   python manage.py runserver
   ```

---

## Тестовые аккаунты (после `python manage.py seed_data`)

- Администратор: `admin@teamfinder.local` / `admin12345`
- Пользователь 1: `maria@yandex.ru` / `password`
- Пользователь 2: `alex@yandex.ru` / `password`
- Пользователь 3: `elena@yandex.ru` / `password`

## Запуск автотестов

```bash
python manage.py test
```
