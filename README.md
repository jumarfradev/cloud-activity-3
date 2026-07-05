# Cloud Computing · Activity 3 · Clean/Hexagonal FastAPI + PostgreSQL

Authentication and file-storage HTTP API, re-architected with **SOLID
principles** and **hexagonal architecture**, persisting to **PostgreSQL** through
the **Tortoise ORM** (with **Aerich** migrations) and wired with **dependency
injection**. Tokens are always sent in the `Auth` header.

## Architecture at a glance

```
        HTTP (adapter)          DOMAIN (core)               ADAPTERS (infrastructure)
   ┌───────────────────┐   ┌──────────────────────┐   ┌───────────────────────────────┐
   │  api/router.py    │──▶│ controllers (use     │──▶│ persistence/ (Tortoise/Postgres,│
   │  Pydantic schemas │   │ cases) + ports (ABC) │   │ in-memory sessions, local disk, │
   └───────────────────┘   │ + business objects   │   │ httpx auth, pypdf merger)       │
            ▲              └──────────────────────┘   └───────────────────────────────┘
            │                        ▲
      DomainError → HTTP    dependency_injection/ (singleton container
      (mapped in main)      choosing the concrete adapters)
```

The **domain never imports FastAPI, Tortoise, httpx or pypdf**. It depends only
on abstract *ports*; the `dependency_injection` container injects concrete
*adapters* that live in `persistence/`. Swapping a technology (sessions →
Redis, disk → S3) means writing a new adapter and changing one line in the
container.

## Project structure

```
cloud-activity-3/
├── app/
│   ├── main.py                 # FastAPI app, Tortoise (register_tortoise), error handler
│   ├── config.py               # pydantic-settings (env / .env)
│   ├── database.py             # TORTOISE_ORM config (shared with Aerich)
│   ├── shared/exceptions.py    # framework-agnostic domain errors → HTTP codes
│   ├── authentication/
│   │   ├── models.py           # Tortoise User model (external_id = int PK)
│   │   ├── api/router.py
│   │   ├── domain/             # business_objects, ports, controllers
│   │   ├── persistence/        # user_postgres (Tortoise), session_memory
│   │   └── dependency_injection/container.py
│   └── files/
│       ├── models.py           # Tortoise File model (owner_id = int)
│       ├── api/router.py
│       ├── domain/             # business_objects, ports, controllers
│       ├── persistence/        # file_postgres, file_storage_local, auth_http, pdf_merger
│       └── dependency_injection/container.py
├── migrations/                 # Aerich migrations (initial migration included)
├── Dockerfile                  # multi-stage base / dev
├── docker-compose.yml          # db + backend + make_migrations + migrate
├── pyproject.toml              # [tool.aerich] + black/ruff config
└── requirements*.txt
```

## Running it

### Docker Compose

```bash
# 1) create the schema in Postgres (the "migrate" target = aerich upgrade)
docker compose --profile tools run --rm migrate
# 2) start the API
docker compose up backend        # API at http://localhost:8000
```

To generate a new migration after changing a model (the "make_migrations"
target = `aerich migrate`):

```bash
docker compose --profile tools run --rm make_migrations
docker compose --profile tools run --rm migrate
```

### Local (without Docker)

```bash
pip install -r requirements.txt
export POSTGRES_HOST=localhost   # plus user/password/db as needed
aerich upgrade                   # create the schema
uvicorn app.main:app --reload --port 8000
```

Swagger UI at `/docs`, ReDoc at `/redoc`.

## API reference

Tokens always travel in the `Auth` header.

| Method | Path            | Input                        | Success | Errors |
| ------ | --------------- | ---------------------------- | ------- | ------ |
| POST   | `/register`     | email, password, [name/addr] | 201     | 409, 422 |
| POST   | `/login`        | email, password              | 200 + token | 401 |
| POST   | `/logout`       | `Auth`                       | 200     | 401 |
| GET    | `/introspect`   | `Auth`                       | 200 + user | 401 |
| GET    | `/files`        | `Auth`                       | 200 (list) | 401 |
| POST   | `/files`        | filename, [description]      | 201 + id | 401, 422 |
| GET    | `/files/{id}`   | `Auth`                       | 200 (info) | 401, 403, 404 |
| POST   | `/files/{id}`   | multipart content            | 200     | 401, 403, 404 |
| DELETE | `/files/{id}`   | `Auth`                       | 200     | 401, 403, 404 |
| POST   | `/files/merge`  | file_ids (≥2)                | 201 + id | 400, 401, 403, 404, 415 |

## Design decisions

**Hexagonal layering per app.** `api` (routers + Pydantic) is a driving adapter;
`domain` (controllers/use cases, ports, business objects) is the framework-free
core; `persistence` holds the driven adapters; `dependency_injection` is the
composition root. Imports only ever point inward.

**SOLID.** *SRP*: one controller class per endpoint, exposed via `__call__`.
*OCP/LSP*: adapters are interchangeable behind their ports. *ISP*: small,
focused ports (`UserPersistencePort`, `SessionPersistencePort`,
`FileStoragePort`, `PdfMergerPort`, `AuthenticationPort`). *DIP*: controllers
depend on abstractions; the container injects concretions.

**Dependency injection.** `dependency-injector` singleton providers build the
graph. Concrete implementations are chosen only in the containers.

**Business objects.** `UserBO` / `FileBO` carry data across layers, so neither
the Tortoise models nor the Pydantic schemas leak into the domain.

**PostgreSQL + Tortoise + Aerich.** Async ORM (asyncpg driver) with `register_
tortoise`. Aerich owns the schema; the `make_migrations`/`migrate` compose
targets map to `aerich migrate` / `aerich upgrade`.

**User identity.** Login is by e-mail (validated `EmailStr`). Each user gets a
unique **integer** `external_id` (the User primary key), which is what is stored
on each file as `owner_id`.

**Microservice boundary.** `files` never imports `authentication` nor reads its
tables. It validates tokens by calling `/introspect` over HTTP (async → no
deadlock) behind an `AuthenticationPort`. Consistently, `owner_id` is a plain
integer, **not** a cross-app ForeignKey, so the files service does not depend on
the auth schema.

**What is NOT in the relational DB.** Session tokens live in an in-memory
adapter (Redis later) and file blobs live on disk (S3/MinIO later) — only
metadata is relational. Both are stressed design rules from the course.

**Status codes.** 201 (creation), 409 (duplicate e-mail), 401 (bad
credentials / invalid token, uniform on login to prevent user enumeration), 403
(authenticated but not the owner), 404 (missing file), 400 (merge of <2 files or
a file without content), 415 (merge source not a PDF). Domain raises
framework-free `DomainError`s that a single handler maps to these codes.

## Delivery / GitHub

```bash
git init && git add . && git commit -m "Activity 3: hexagonal FastAPI + PostgreSQL"
git branch -M main
git remote add origin <YOUR_PRIVATE_REPO_URL>
git push -u origin main
git rev-parse HEAD     # copy this hash into the submission text
```

Keep the repo private and ensure `.env` stays ignored (it is). The committed
code must match the delivered `.zip` exactly.
