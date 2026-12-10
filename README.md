# Каталог видеокурсов

[![Catalog CI](https://github.com/akrarama/webProject/actions/workflows/ci.yml/badge.svg?branch=final%2Fcatalog)](https://github.com/akrarama/webProject/actions/workflows/ci.yml)

Студент выбирает курсы, смотрит уроки и отмечает пройденное. Администратор ведёт каталог и загружает видео. Счётчики обновляются по WebSocket, а помощник подбирает материалы по интересам.

[Карта кодовой базы](#карта-кодовой-базы) · [Разбор записи на курс](#как-объяснить-запись-на-курс) · [Материалы для защиты](#материалы-для-защиты)

## Запуск

Нужны Git и Docker Compose v2. Ветка сдачи — `final/catalog`. Из терминала выполните три команды.

```sh
git clone -b final/catalog https://github.com/akrarama/webProject.git course-catalog-team && cd course-catalog-team
cp .env.example .env
docker compose up --build --wait
```

Откройте [каталог](http://localhost:3000/courses) или [Swagger API](http://localhost:8000/docs). Миграции и учебные данные применяются автоматически. При первом локальном старте генерируются собственные пароль БД и ключ JWT. По умолчанию AI работает в mock без ключа и сетевых вызовов.

| Учебная роль | Почта | Пароль только для локального входа |
|---|---|---|
| Администратор | admin@example.com | admin-demo-password |
| Студент с начатым курсом | aigerim@example.com | aigerim-demo-pass |
| Студент с записью | daniyar@example.com | daniyar-demo-pass |
| Студент без записей | asel@example.com | asel-demo-password |

## Проверка

Из корня проекта в отдельном окружении Python выполните команды ниже. Скрипт работает с development-стеком в режиме mock. Если поменяли адреса или лимит файла, передайте те же `API_URL`, `WEB_URL`, `MAX_VIDEO_MB` скрипту. Он создаёт служебные учётные записи с уникальной почтой, удаляет свои курсы, уроки и записи. Регистрация остаётся в базе, как при обычном использовании.

```sh
python -m pip install httpx websockets
python check_all.py
docker compose exec api python start.py alembic check
```

`docker compose down` останавливает приложение. Следующий `docker compose up -d --wait` поднимает его с прежней базой и роликами. Пересчитать индекс после смены модели можно командой `docker compose run --rm api python reindex.py`.

## Публичный адрес

Площадка пока не выделена. Для размещения нужны HTTPS, постоянные тома PostgreSQL и видео, переменные production и пересборка web с публичными адресами. Подробности приведены в [архитектуре](docs/ARCHITECTURE.md#развёртывание).

## Карта кодовой базы

Для первого знакомства откройте [страницу курса](web/src/app/courses/%5Bid%5D/page.tsx) и [точку входа FastAPI](api/main.py). В первой видно, какие данные запрашивает экран и какие действия доступны пользователю. Во второй перечислены подключённые маршруты и общие настройки API.

```mermaid
flowchart LR
    B[Браузер] -->|Страницы и формы| N[Next.js]
    N -->|REST и GraphQL| F[FastAPI]
    B -->|Публичные фильтры| F
    B <-->|WebSocket по билету| F
    F --> S[Сервисы]
    S --> D[(PostgreSQL)]
    S --> V[(Видео на диске)]
    S -->|Режим live| AI[OpenAI]
```

### Где искать код

| Задача | С чего начать | Как устроено |
|---|---|---|
| Найти экран по адресу | [web/src/app](web/src/app) | Каждый `page.tsx` описывает страницу. Например, в `/courses/modern-frontend` параметр `[id]` равен `modern-frontend`. |
| Разобрать фильтры | [Первая страница](web/src/app/courses/page.tsx) → [Catalog](web/src/components/Catalog.tsx) | Next.js загружает первую страницу на сервере. После изменения фильтра браузер запрашивает публичный список курсов. |
| Понять вход и права | [Действие формы](web/src/app/login/actions.ts) → [сессия](web/src/lib/session.ts) → [проверка страницы](web/src/lib/dal.ts) | Сервер Next.js сохраняет JWT в cookie. FastAPI проверяет токен и читает роль из базы в [зависимостях доступа](api/routers/auth.py). |
| Изменить правило регистрации или входа | [Сервис авторизации](api/services/auth.py) и [правила безопасности](api/core/security.py) | `register_user` создаёт студента и учётную запись в одной транзакции. `login_user` учитывает неудачные попытки в PostgreSQL. |
| Найти REST-операцию | [api/routers](api/routers) → [api/services](api/services) | Обработчик принимает HTTP-запрос и выбирает проверку доступа. Сервис применяет правила и обращается к базе. |
| Разобрать «Мои курсы» | [Страница](web/src/app/my-courses/page.tsx) → [запрос](web/src/lib/my-courses.ts) → [схема GraphQL](api/routers/graphql.py) | [DataLoader](api/routers/graphql_context.py) собирает идентификаторы и загружает данные группами в пределах одного запроса. |
| Изменить формы администратора | [Страницы управления](web/src/app/admin/courses) и [формы](web/src/components/admin) | Для курса, урока и загрузки видео есть отдельные компоненты. `useAdminForm` управляет ожиданием, ошибками и обновлением страницы. |
| Проследить выдачу видео | [Плеер](web/src/components/Player.tsx) → [маршруты уроков](api/routers/lessons.py) → [работа с файлами](api/services/video.py) | Браузер запрашивает файл через Next.js. API проверяет доступ. При перемотке `byte_range` определяет нужные байты, `chunks` читает их частями. |
| Изменить расчёт прогресса | [Сервис уроков](api/services/lessons.py) | Функцию `progress_for` используют REST и GraphQL. Она считает процент и выбирает первый непройденный урок по порядку. |
| Понять рекомендации и поиск | [Форма](web/src/components/Assistant.tsx) → [маршруты](api/routers/advisor.py) → [сервис](api/services/advisor.py) | `vector` строит вектор, `ranked` сортирует курсы, `ask_catalog` формирует ответ с источниками. [Промпт](api/prompts/advisor.md) и [пересчёт индекса](api/reindex.py) вынесены отдельно. |
| Найти проверку перед изменением кода | [check_all.py](check_all.py) | Начните с `run`. Порядок действий виден по вызовам функций. Например, `check_enrollment` проверяет запись на курс, `check_playback` — воспроизведение, а `check_graphql` — запросы GraphQL. |

### Как объяснить запись на курс

1. На странице курса студент нажимает «Записаться». [ActionButton](web/src/components/ActionButton.tsx) вызывает [request](web/src/lib/request.ts) и отправляет `courseId` и `studentId` на `POST /api/enrollments`.
2. [Серверный маршрут Next.js](web/src/app/api/%5B...parts%5D/route.ts) проверяет источник запроса. Функция `backend` из [dal.ts](web/src/lib/dal.ts) читает cookie и добавляет токен в заголовок запроса к FastAPI.
3. В [create_enrollment](api/routers/catalog.py) зависимость `CurrentUser` определяет пользователя. `require_owner` проверяет, имеет ли он право записать указанного студента.
4. [enroll](api/services/enrollments.py) создаёт запись. Уникальное ограничение в [модели Enrollment](api/models/catalog.py) защищает от дубля даже при двух одновременных запросах. Повторная запись даёт HTTP 409 через [обработку ошибок БД](api/services/errors.py) и [Problem Details](api/core/problem.py).
5. После успешного сохранения [broadcast](api/routers/realtime.py) отправляет событие `enrollment.created`. [LiveCounts](web/src/components/LiveCounts.tsx) обновляет число записанных в открытых окнах.

### Что менять вместе

- **Поле в базе.** Обновите [модели каталога](api/models/catalog.py) или [модели обучения](api/models/learning.py), добавьте [миграцию Alembic](api/alembic/versions) и выполните `alembic check` в контейнере. При необходимости измените [учебные данные](api/services/bootstrap.py).
- **Поле в ответе.** Сверьте [схемы Pydantic](api/models/schemas.py), [типы TypeScript](web/src/lib/catalog.ts) и поля GraphQL для соответствующего экрана. Например, `duration_seconds` в Python приходит в JSON как `durationSeconds`.
- **Маршрут.** Укажите права, проверьте [документацию OpenAPI](api/core/openapi_docs.py) и добавьте сценарий в [check_all.py](check_all.py). Для действий по cookie проверьте список разрешённых путей в серверном маршруте Next.js.
- **Запуск.** [Compose](docker-compose.yml) связывает сервисы. [start.py](api/start.py) запускает миграции, демоданные и API. Параметры описаны в [.env.example](.env.example), автоматическая проверка — в [ci.yml](.github/workflows/ci.yml).

В [contrib/data-security](contrib/data-security) сохранены ранние варианты модулей для командного ревью. Рабочие версии находятся в `api/` и `web/src/`.

## Материалы для защиты

[План](docs/PROPOSAL.md) · [Схема и права](docs/ARCHITECTURE.md) · [Демонстрация на 7 минут](docs/DEMO.md) · [Команда](docs/TEAM.md) · [Использование AI](docs/AI_USE.md)
