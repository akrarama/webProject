# Предложение проекта

Мы вчетвером развиваем каталог лабораторной 9 до полноценной системы обучения. Гость выбирает и фильтрует курсы. Студент регистрируется, смотрит видеоуроки, отмечает пройденное и возвращается к следующему занятию. Администратор наполняет каталог и управляет роликами.

**Технологии.** FastAPI (Python 3.13, SQLAlchemy/Alembic, Strawberry GraphQL, PyJWT, Argon2), PostgreSQL 18, Next.js 16 (React, TypeScript), Docker Compose, GitHub Actions CI и OpenAI SDK для режима `AI_MODE=live` (по умолчанию работает локальный `mock` без ключей).

| Функция | Ценность и объём | Страницы, модули и права |
|---|---|---|
| Избранное, 1 балл | Студент откладывает курс до записи. Пара `(student_id, course_id)` уникальна | `/favorites` (`web/src/app/favorites/page.tsx`), кнопки на карточке. `GET /favorites`, `PUT` и `DELETE /favorites/{course_id}` работают только с текущим профилем студента |
| Похожие курсы, 1 балл | Подбираем продолжение обучения по векторам уже построенного индекса | Карточка курса, публичный `GET /courses/{course_id}/similar`. Исходный курс исключается |
| SEO и шаринг, 1 балл | Ссылки на курсы и уроки получают собственные заголовки и описания, а карточка курса — изображение превью | `generateMetadata`, `web/src/app/courses/[id]/opengraph-image.tsx`, публичные `web/src/app/sitemap.ts` и `web/src/app/robots.ts`. Защищённый контент сохраняет проверки доступа |

```mermaid
flowchart LR
    B[Браузер] -->|Страницы, cookie, Range видео через Route Handler| W[Next.js 16]
    W -->|REST / GraphQL с Bearer| A[FastAPI]
    B <-->|Публичные фильтры и WebSocket по билету| A
    A --> D[(PostgreSQL 18)]
    A --> V[(Приватный том видео)]
    A -->|только режим live| O[OpenAI API]
```

```mermaid
erDiagram
    STUDENTS |o--o| USERS : profile
    COURSES ||--o{ LESSONS : contains
    STUDENTS ||--o{ LESSON_PROGRESS : completes
    LESSONS ||--o{ LESSON_PROGRESS : measured
    COURSES ||--o{ FAVORITES : saved
    STUDENTS ||--o{ FAVORITES : owns
    COURSES ||--o| COURSE_EMBEDDINGS : represents
    COURSES ||--o{ ENROLLMENTS : offers
    STUDENTS ||--o{ ENROLLMENTS : joins
    LOGIN_ATTEMPTS {
        text email
        timestamptz attempted_at
    }
```

*(Дополнительно в миграции `0004_learning.py` хранится служебная таблица `seed_versions` для идемпотентной загрузки учебных данных.)*

| Неделя | Илья, Python | Акрам, PostgreSQL | Дияр, TypeScript | Дамир, Docker |
|---|---|---|---|---|
| 10 | Регистрация и права (RBAC) | Ограничения, транзакции и таблица попыток входа | Вход, регистрация и cookie-сессия | Подготовка проверок (`check_all.py`) |
| 11 | Загрузка видео и CRUD уроков | Миграции `0004`–`0005` и однократная загрузка примеров | Админка курсов и уроков | Docker Compose, `docker/db-start.sh` и именованные тома |
| 12 | WebSocket-билеты и события | Запросы прогресса и индексы | Плеер, прогресс-бар и live-счётчики | GitHub Actions CI и `scripts/static_security_check.py` |
| 13 | Рекомендации и режим `mock` | Таблица векторов (`course_embeddings`) | Интерфейс помощника и избранное | Конфигурация AI-переменных |
| 14 | Семантический поиск и RAG | Сверка моделей и миграций, индекс записей | SEO-метаданные, доступность и адаптивность | Аудит, `.dockerignore`, LF-нормализация, описания OpenAPI (`api/core/openapi_docs.py`) и проверка `ENV=production` |
| 15 | Демонстрация прав доступа | Разбор ER-модели и миграций | Демонстрация сценария студента | Подготовка HTTPS и постоянного хранилища (DEP-05) |

## Основные риски и меры

- **Обрыв загрузки видео** — запись во временный файл с очисткой при ошибке и переименованием до коммита и удалением старого файла после него (`api/services/video.py`).
- **Потеря данных и роликов при перезапуске или деплое** — четыре именованных тома (`pgdata`, `videos`, `signing`, `credentials`) и проверка сохранности в CI (`.github/workflows/ci.yml`).
- **Отказ или перегрузка AI-провайдера** — общий лимит 10 запросов/мин на пользователя и детерминированный локальный режим `mock`.
- **Подбор пароля (brute force)** — блокировка по скользящему окну в PostgreSQL (`login_attempts`) и `DUMMY_HASH`, чтобы не выдавать существование e-mail.
- **Потеря событий после перезапуска** — переподключение WebSocket с повторным чтением текущих счётчиков через REST.
- **Ошибки конфигурации в production** — fail-fast валидация в `api/core/config.py` (обязательный `SECRET_KEY`, `HTTPS` в `FRONTEND_ORIGIN`, отключение `/docs`, `/redoc`, `/openapi.json` и GraphQL introspection при `ENV=production`) и статическая проверка `scripts/static_security_check.py`.
