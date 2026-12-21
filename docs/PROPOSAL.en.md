# Project Proposal

We are a four-person team extending our Lab 9 course catalog into a full learning platform. Guests browse and filter courses, students register, watch video lessons, track progress, and return to where they left off, and administrators manage catalog courses, lessons, and uploaded videos.

**Technology stack.** FastAPI (Python 3.13, SQLAlchemy/Alembic, Strawberry GraphQL, PyJWT, Argon2), PostgreSQL 18, Next.js 16 (React, TypeScript), Docker Compose, GitHub Actions CI, and the OpenAI SDK for `AI_MODE=live` (default is local `mock` mode with no API keys required).

| Feature | Value and Scope (Points) | Pages, Modules, and Access Rules |
|---|---|---|
| Favorites (1 pt) | Students bookmark courses before enrolling. Each `(student_id, course_id)` pair is unique | `/favorites` (`web/src/app/favorites/page.tsx`), a marker in the catalog and a toggle on the course page. `GET /favorites`, `PUT /favorites/{course_id}`, and `DELETE /favorites/{course_id}` operate on the signed-in student profile |
| Similar courses (1 pt) | Recommends related courses using vectors from the existing embeddings index | Course detail page and public `GET /courses/{course_id}/similar`. The source course is always excluded |
| SEO and sharing (1 pt) | Course and lesson links include metadata titles and descriptions, and course pages expose a share image | `generateMetadata`, `web/src/app/courses/[id]/opengraph-image.tsx`, public `web/src/app/sitemap.ts` and `web/src/app/robots.ts`. Protected content keeps its access checks |

```mermaid
flowchart LR
    B[Browser] -->|Pages, cookies, video Range via Route Handler| W[Next.js 16]
    W -->|REST / GraphQL with Bearer| A[FastAPI]
    B <-->|Public filters and WebSocket ticket| A
    A --> D[(PostgreSQL 18)]
    A --> V[(Private video volume)]
    A -->|live mode only| O[OpenAI API]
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

*(Migration `0004_learning.py` also includes a `seed_versions` table for idempotent seed loading.)*

| Week | Ilya (Python) | Akram (PostgreSQL) | Diyar (TypeScript) | Damir (Docker) |
|---|---|---|---|---|
| 10 | Registration and RBAC | Constraints, transactions, and login-attempt table | Login, registration, and cookie session handling | Verification scripts (`check_all.py`) |
| 11 | Video upload and lesson CRUD | Migrations `0004`–`0005` and idempotent seeding | Admin UI for courses and lessons | Docker Compose, `docker/db-start.sh`, and named volumes |
| 12 | WebSocket tickets and broadcasts | Progress queries and indexes | Video player, progress bar, and live counters | GitHub Actions CI and `scripts/static_security_check.py` |
| 13 | Recommendations and `mock` mode | Course embeddings table (`course_embeddings`) | Assistant UI and favorites | AI environment configuration |
| 14 | Semantic search and RAG | Index and constraint verification | SEO metadata, accessibility, and responsive UI | Full-stack audit, `.dockerignore`, LF normalization, OpenAPI docs (`api/core/openapi_docs.py`), and `ENV=production` verification |
| 15 | Access-control demo | ER model and migration walkthrough | Student user-flow demo | HTTPS production deployment with persistent disks (`DEP-05`, pending) |

## Risks and Mitigations

- **Interrupted video uploads** — streamed to a temporary file with cleanup on failure and atomic rename before DB commit and removal of the previous file after commit (`api/services/video.py`).
- **Ephemeral storage across restarts or deploys** — four named Docker volumes (`pgdata`, `videos`, `signing`, `credentials`) and automated persistence verification in `.github/workflows/ci.yml`.
- **AI service outages or rate spikes** — shared per-user limit of 10 requests/min and deterministic local `mock` mode.
- **Brute-force login attempts** — PostgreSQL-backed sliding-window lockout (`login_attempts`) plus `DUMMY_HASH` to avoid leaking whether an email exists.
- **Dropped real-time events across restarts** — WebSocket reconnection with REST counter resynchronization.
- **Production misconfiguration** — fail-fast validation in `api/core/config.py` (required `SECRET_KEY`, HTTPS `FRONTEND_ORIGIN`, disabled `/docs`, `/redoc`, `/openapi.json` and GraphQL introspection under `ENV=production`) and `scripts/static_security_check.py`.
