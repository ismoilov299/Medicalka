# Mini Social Network Backend

A small but production-shaped social-network backend: users, posts, comments, likes,
JWT authentication, email verification, and background cleanup of stale accounts.

Built with **FastAPI**, **async SQLAlchemy 2.0**, **PostgreSQL**, **Celery + Redis**, and
**Docker**. The emphasis is on clean, layered architecture and code quality.

---

## Features

**Must-have**
- UUID-keyed models: `User`, `Post`, `Comment`, `Like`, `EmailVerificationToken`
- JWT authentication (register / login / me) with bcrypt password hashing
- Email verification with expiring, single-use tokens (no SMTP — token returned by the API)
- Posts / comments / likes CRUD with ownership and verification rules
- `/feed` (a.k.a. `/all`): users → their posts → ids of users who liked each post
- Pagination, full-text-ish search (`ILIKE`), and `created_at` date filtering
- Strict input validation (Pydantic v2)
- Background cleanup of expired unverified users via **Celery Beat** (broker required)
- Dockerized: `app`, `db`, `redis`, `worker`, `beat` via `docker compose`
- Alembic migrations
- Tests for auth, permissions, likes, and posts

**Bonus included**
- Login rate limiting (Redis fixed-window, fail-open) — bruteforce protection
- GitHub Actions CI (lint + format check + tests with Postgres/Redis service containers)
- pre-commit hooks (ruff lint + format, hygiene hooks)
- Multi-stage Docker build, non-root runtime user
- Auto-generated OpenAPI/Swagger docs

---

## Tech stack

| Concern          | Choice                                             |
| ---------------- | -------------------------------------------------- |
| Web framework    | FastAPI                                            |
| ORM / DB driver  | SQLAlchemy 2.0 (async) + asyncpg                   |
| Database         | PostgreSQL 16                                       |
| Migrations       | Alembic                                            |
| Background tasks | Celery 5 + Redis (broker & result backend) + Beat  |
| Auth             | PyJWT + pwdlib (bcrypt)                            |
| Validation/config| Pydantic v2 + pydantic-settings                    |
| Tests            | pytest + pytest-asyncio + httpx                    |
| Lint/format      | ruff + pre-commit                                  |

---

## Architecture

The code is organised into clear layers so responsibilities stay separated and the
business logic is testable without the web framework:

```
HTTP request
   │
   ▼
api/        FastAPI routers + dependencies (auth, pagination, admin guard)
   │        thin: parse input, call a service, return a schema
   ▼
services/   business logic & rules (permissions, like rules, verification)
   │        raises framework-agnostic domain errors (app/core/exceptions.py)
   ▼
repositories/ data access (SQLAlchemy queries, eager loading)
   │
   ▼
models/     SQLAlchemy ORM models   ◄── schemas/ define the public API contract
```

```
app/
├── main.py              # app factory, exception handler, /health
├── core/                # config, security (JWT/hash), rate_limit, exceptions
├── db/                  # declarative base + async session/engine
├── models/              # User, Post, Comment, Like, EmailVerificationToken
├── schemas/             # Pydantic request/response models + validation rules
├── repositories/        # data-access layer
├── services/            # business logic, returns DTO schemas
├── api/
│   ├── deps.py          # current_user / verified_user / pagination / admin guard
│   └── v1/              # auth, users, posts, comments, likes, feed, admin routers
└── tasks/               # Celery app + cleanup task
alembic/                 # migrations
tests/                   # pytest suite
```

---

## Quick start (Docker)

Requires Docker + Docker Compose.

```bash
cp .env.example .env
docker compose up --build
```

This starts five services: **db**, **redis**, **app** (runs migrations on boot, then
Uvicorn), **worker** (Celery), and **beat** (Celery scheduler).

- API base URL: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Health: `http://localhost:8000/health`

---

## Example requests

> There is no real SMTP. `register` returns the `verification_token` so you can complete
> the flow directly.

```bash
# 1) Register (creates an unverified user)
curl -s -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"michael@example.com","username":"michael","full_name":"Michael Scott","password":"password123"}'

# -> copy "verification_token" from the response

# 2) Verify the email
curl -s "http://localhost:8000/api/v1/auth/verify-email?token=PASTE_TOKEN_HERE"

# 3) Login -> access token
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"michael@example.com","password":"password123"}'

TOKEN=PASTE_ACCESS_TOKEN

# 4) Create a post (requires a verified user)
curl -s -X POST http://localhost:8000/api/v1/posts \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"title":"hello world","content":"i love rust"}'

# 5) Comment / like
curl -s -X POST http://localhost:8000/api/v1/posts/POST_ID/comments \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"content":"great post"}'
curl -s -X POST http://localhost:8000/api/v1/posts/POST_ID/like \
  -H "Authorization: Bearer $TOKEN"

# 6) Listing, search, date filter, pagination
curl -s "http://localhost:8000/api/v1/posts?q=rust&limit=10&offset=0"
curl -s "http://localhost:8000/api/v1/posts?date_from=2026-01-01T00:00:00Z"

# 7) Feed (users -> posts -> like user-ids)
curl -s "http://localhost:8000/api/v1/feed?limit=20&offset=0"
```

---

## Access control (§1.4)

| Action                              | Unverified | Verified (owner) |
| ----------------------------------- | :--------: | :--------------: |
| Login, view posts/feed              |     ✅     |        ✅        |
| Like / unlike a post                |     ✅     |        ✅        |
| Create post / comment               |     ❌     |        ✅        |
| Edit / delete own post / comment    |     ❌     |        ✅        |
| Edit / delete *someone else's*      |     ❌     |    ❌ (403)      |

Rules: a user cannot like their own post (403) and cannot like the same post twice
(409, also enforced by a DB unique constraint on `(user_id, post_id)`).

---

## Background tasks (§1.11)

- The Celery **worker** processes tasks; **beat** schedules
  `cleanup_unverified_users` hourly. It deletes users with `is_verified = false`
  whose accounts are older than `UNVERIFIED_USER_TTL_HOURS` (default 24h).
- You can also trigger it on demand (it is still executed by the worker, not inline):

```bash
curl -s -X POST http://localhost:8000/api/v1/admin/cleanup-unverified \
  -H "X-Admin-Token: super-secret-admin-token"
```

> Note: Celery workers are synchronous, so the task runs its async DB work via
> `asyncio.run` using a short-lived `NullPool` engine (avoids reusing the app's pooled
> engine across event loops).

---

## Running tests

Tests run against a real PostgreSQL database (the models use Postgres-specific types).

```bash
# Easiest: use the compose Postgres, create a test DB once
docker compose up -d db
docker compose exec db createdb -U postgres social_test

pip install -e ".[dev]"
export TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/social_test
pytest -q
```

CI runs the same suite automatically with Postgres/Redis service containers
(see `.github/workflows/ci.yml`).

---

## Migrations, linting, hooks

```bash
alembic upgrade head          # apply migrations (the app does this on startup)
alembic revision --autogenerate -m "message"

ruff check .                  # lint
ruff format .                 # format
pre-commit install            # enable git hooks
```

---

## Configuration

All settings come from environment variables (see `.env.example`). Key ones:

| Variable                          | Default                         | Purpose                          |
| --------------------------------- | ------------------------------- | -------------------------------- |
| `SECRET_KEY`                      | —                               | JWT signing key                  |
| `ACCESS_TOKEN_EXPIRE_MINUTES`     | `60`                            | Access token lifetime            |
| `POSTGRES_*`                      | docker defaults                 | Database connection              |
| `DATABASE_URL` (optional)         | _(unset)_                       | Full DB URL; overrides `POSTGRES_*` |
| `REDIS_URL`                       | `redis://redis:6379/0`          | Celery broker & rate limiter     |
| `EMAIL_VERIFICATION_TTL_HOURS`    | `24`                            | Verification token lifetime      |
| `UNVERIFIED_USER_TTL_HOURS`       | `24`                            | Cleanup threshold                |
| `ADMIN_TOKEN`                     | —                               | Guards the admin cleanup endpoint|
| `LOGIN_RATE_LIMIT_*`              | `5` / `60s`                     | Login throttling                 |

---

## Not implemented (intentional scope, possible future work)

The task marks these as optional; they were left out to keep the Must-have solid:

- Real SMTP email delivery (the verification token is returned by the API instead)
- Automatic TTL deletion of old posts
- Refresh tokens / token revocation

These are small, isolated additions given the current architecture.
