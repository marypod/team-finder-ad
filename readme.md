# TeamFinder (Вариант 3 — навыки проектов и фильтрация по навыкам)

Веб-приложение на Django для поиска команды в Pet-проекты.

## Реализованный вариант

Выполнен **Вариант 3**: управление необходимыми навыками проектов (автодополнение, добавление существующих и создание новых навыков, удаление без перезагрузки страницы) и фильтрация списка проектов по навыкам (`?skill=<Название>`).

---

## Быстрый запуск через Docker Compose

1. Склонируйте репозиторий и перейдите в папку проекта:

   ```bash
   git clone https://github.com/marypod/team-finder-ad.git
   cd team-finder-ad
   ```

2. Создайте `.env` на основе `.env_example`:

   ```bash
   cp .env_example .env
   ```

3. Запустите PostgreSQL и Django в контейнерах:

   ```bash
   docker compose up --build -d
   ```

4. (Опционально) Заполните базу тестовыми пользователями, навыками и проектами:

   ```bash
   docker compose exec web python manage.py seed_data
   ```

Приложение будет доступно по адресу [http://localhost:8000](http://localhost:8000).

Админка Django доступна по адресу [http://localhost:8000/admin/](http://localhost:8000/admin/).

---

## Локальный запуск (с PostgreSQL)

1. Склонируйте репозиторий и перейдите в папку проекта:

   ```bash
   git clone https://github.com/marypod/team-finder-ad.git
   cd team-finder-ad
   ```

2. Создайте и активируйте виртуальное окружение, установите зависимости:

   ```bash
   python -m venv venv
   # Windows (PowerShell):
   venv\Scripts\Activate.ps1
   # Linux/macOS:
   # source venv/bin/activate
   pip install -r requirements.txt
   ```

3. Создайте `.env` из `.env_example`, укажите параметры вашей PostgreSQL (по умолчанию `POSTGRES_PORT=5436` под порт `5436:5432` в `docker-compose.yml`).

4. Если нужно поднять только PostgreSQL через Docker:

   ```bash
   docker compose up -d db
   ```

5. Примените миграции, загрузите тестовые данные и запустите сервер:

   ```bash
   python manage.py migrate
   python manage.py seed_data
   python manage.py runserver
   ```

---

## Тестовые аккаунты (после `python manage.py seed_data`)

- Администратор: `admin@teamfinder.local` / `admin12345` (доступ в админку: `/admin/`)
- Пользователь 1: `maria@yandex.ru` / `password`
- Пользователь 2: `alex@yandex.ru` / `password`
- Пользователь 3: `elena@yandex.ru` / `password`

## Технологии

- Python 3.11, Django 5.2
- PostgreSQL 16 (docker-compose, volumes для данных)
- Pillow (генерация аватарок), python-decouple (переменные окружения)
- Docker Compose, GitHub Actions (CI)

## Запуск автотестов

```bash
python manage.py test
```

## Автор

Поднебесная Мария — [github.com/marypod](https://github.com/marypod)
