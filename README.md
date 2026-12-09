# Employee Management System

[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-19-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.x-D71F00)](https://www.sqlalchemy.org/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/compose/)

A backend REST API for managing users, departments, employees, projects, and employee-to-project assignments. The API is built with FastAPI and SQLAlchemy and stores data in PostgreSQL. There is no frontend in this repository; FastAPI provides interactive API documentation through Swagger UI.

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Setup and Installation](#setup-and-installation)
- [API Documentation](#api-documentation)
- [Database Schema](#database-schema)
- [Testing](#testing)
- [Environment Variables](#environment-variables)
- [Security Notes](#security-notes)
- [Planned Improvements](#planned-improvements)
- [Author and License](#author-and-license)

## Features

- CRUD APIs for users, departments, employees, and projects.
- Employee-to-project assignment and removal through an association model.
- Password hashing for users; password hashes are excluded from API responses.
- Pydantic request validation, including email, date, and project-status validation.
- SQLAlchemy relationships and database constraints for unique values and foreign keys.
- Eager loading for employee department and project employee views.
- Alembic migration configuration and an initial migration.
- Docker Compose configuration for a FastAPI backend and a separate PostgreSQL 19 service with persistent storage.
- Health endpoint at `/health`.

The current API does not implement authentication or authorization.

## Tech Stack

| Technology | Use |
|---|---|
| Python 3.12 | Docker runtime image; application language |
| FastAPI | REST API and OpenAPI/Swagger documentation |
| PostgreSQL 19 | Relational database, including the configured Docker service |
| SQLAlchemy 2.x | ORM, database engine, and model relationships |
| Pydantic 2 | Request and response validation |
| Alembic | Database migration management |
| Psycopg 3 | PostgreSQL driver |
| Docker and Docker Compose | Container image and two-service development deployment |
| Pytest | API and ORM tests |

Dependencies and pinned versions are listed in [`requirements.txt`](requirements.txt).

## System Architecture

This repository contains a backend REST API and database, with no frontend. In Docker Compose, the backend connects to the database using the `db` service hostname and PostgreSQL's internal port `5432`. The API is published on host port `8000`; PostgreSQL is published on host port `5434` by default.

```mermaid
flowchart LR
    Client[API client or Swagger UI] -->|HTTP :8000| Backend[FastAPI backend]
    Backend -->|SQLAlchemy + Psycopg\nDOCKER_DATABASE_URL: db:5432| Database[(PostgreSQL 19 service: db)]
    Host[Host machine :5434] -->|port mapping to :5432| Database
    Database --- Volume[(employee_management_pgdata)]
```

Compose waits for the database health check before starting the backend. The application does not automatically run Alembic migrations on startup or during image build.

## Project Structure

```text
employee_management/
├── app/
│   ├── __init__.py
│   ├── dependencies/
│   │   ├── auth.py
│   │   ├── database.py
│   │   └── __init__.py
│   ├── exceptions/__init__.py
│   ├── middleware/__init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── department.py
│   │   ├── employee.py
│   │   ├── project.py
│   │   └── employee_project.py
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py (not registered in app.main)
│   │   ├── users.py
│   │   ├── departments.py
│   │   ├── employees.py
│   │   └── projects.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── department.py
│   │   ├── employee.py
│   │   ├── project.py
│   │   └── employee_project.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py
│   │   ├── user_service.py
│   │   ├── department_service.py
│   │   ├── employee_service.py
│   │   ├── project_service.py
│   │   ├── employee_project_service.py
│   │   └── relationship_queries.py
│   ├── utils/__init__.py
│   ├── database.py
│   └── main.py
├── alembic/
│   ├── versions/
│   │   └── 7f6970291f5a_create_employee_management_tables.py
│   ├── env.py
│   └── script.py.mako
├── tests/
│   ├── test_user_api.py
│   ├── test_department_api.py
│   ├── test_employee_project_api.py
│   └── test_relationships.py
├── .dockerignore
├── .env.example
├── .gitignore
├── .env (local, ignored)
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── test_db.py (excluded from Docker image)
└── README.md
```

`app/routers` defines HTTP endpoints, `app/schemas` defines Pydantic contracts, `app/services` contains database operations, and `app/models` defines SQLAlchemy tables and relationships. `app/database.py` loads `DATABASE_URL`, creates the SQLAlchemy engine and session factory, and defines the shared declarative base. The auth-named router, schema, service, and dependency files are not wired into `app.main`'s routes. `alembic/versions` contains the tracked schema revision. Tests use isolated SQLite databases rather than the configured PostgreSQL database. The tree omits virtual environments, caches, and ignored local database artifacts.

## Prerequisites

For the containerized setup:

- Docker Desktop (Windows/macOS) or Docker Engine.
- Docker Compose plugin (`docker compose` command).
- A free host port `8000` for the API and a free host port `5434` for the Docker PostgreSQL service, unless `DB_HOST_PORT` is changed.

For running the API outside Docker, use Python 3.12 and a reachable PostgreSQL database. Install the dependencies from `requirements.txt` and provide `DATABASE_URL` in the root `.env` file.

## Setup and Installation

### Clone the repository

```bash
git clone <repository-url>
cd employee_management
```

Replace `<repository-url>` with the repository's clone URL.

### Configure environment variables

The application reads `DATABASE_URL`. Docker Compose also reads database settings from the root `.env` file. The current Compose file requires `DB_NAME`, `DB_USER`, `DB_PASSWORD`, and `DOCKER_DATABASE_URL`; `DB_HOST_PORT` is optional and defaults to `5434`.

Review `.env.example` before using it. In its current state, it appears to contain a non-placeholder password value and does not define `DOCKER_DATABASE_URL`. Do not copy it unchanged. Replace any credential-like sample values with placeholders, add `DOCKER_DATABASE_URL`, and then create or update `.env` privately. If `.env` already exists, preserve it and add the Docker-specific settings rather than overwriting the file.

The Docker URL must use the Compose hostname and internal port, for example the structure below. Replace each placeholder privately; URL-encode reserved characters in the password.

```dotenv
DB_NAME=employee_management_db
DB_USER=<database-user>
DB_PASSWORD=<private-password>
DB_HOST=db
DB_PORT=5432
DB_HOST_PORT=5434
DOCKER_DATABASE_URL=postgresql+psycopg://<database-user>:<url-encoded-password>@db:5432/<database-name>
```

`DB_HOST` and `DB_PORT` are present in the sample file but are not read by the current Compose file; the backend URL must point to `db:5432`. The backend receives that URL through its `DATABASE_URL` environment setting. For local execution outside Compose, `DATABASE_URL` should instead point to the host-reachable PostgreSQL instance.

### Run locally without Docker

Create and activate a virtual environment, install requirements, then start the actual FastAPI entry point:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

### Start with Docker Compose

After configuring `.env`:

```bash
docker compose config
docker compose up --build -d
docker compose ps
```

`docker compose config` can render environment values. Run it locally and do not share its output if it includes credentials. The database uses the named volume `employee_management_pgdata`, mounted at `/var/lib/postgresql` for the PostgreSQL 19 image. This is a separate Docker database and volume; it does not copy data from a host PostgreSQL instance.

Run the migration explicitly after the database is healthy and the backend container is running:

```bash
docker compose exec backend alembic upgrade head
docker compose exec backend alembic current
```

The initial repository revision is `7f6970291f5a`. Starting Compose does not automatically apply migrations or import sample records. To inspect service logs:

```bash
docker compose logs -f backend
docker compose logs -f db
```

The Compose API URL is <http://localhost:8000>. Swagger UI is at <http://localhost:8000/docs>, ReDoc is at <http://localhost:8000/redoc>, and the health endpoint is <http://localhost:8000/health>. PostgreSQL is available from the host at port `5434` by default; the backend uses `db:5432` internally.

## API Documentation

All routes are currently unauthenticated. Swagger UI at `/docs` shows the generated schemas and lets you make development requests.

### Users

| Method | Route | Purpose | Request body |
|---|---|---|---|
| POST | `/users` | Create user (`201`) | `name`, `email`, `password`; optional `role` (defaults to `employee`) and `is_active` (defaults to `true`) |
| GET | `/users` | List users | None |
| GET | `/users/{user_id}` | Get user by ID | None; `user_id` is a positive integer path parameter |
| PUT | `/users/{user_id}` | Update provided user fields | At least one of `name`, `email`, `password`, `role`, `is_active`; `user_id` is a positive integer path parameter |
| DELETE | `/users/{user_id}` | Delete user (`204`) | None; `user_id` is a positive integer path parameter |

Passwords are hashed before storage. User responses omit both `password` and `password_hash`.

### Departments

| Method | Route | Purpose | Request body |
|---|---|---|---|
| POST | `/departments` | Create department (`201`) | `department_name` (required), `description` (optional or `null`) |
| GET | `/departments` | List departments | None |
| GET | `/departments/{department_id}` | Get department by ID | None; `department_id` is a positive integer path parameter |
| PUT | `/departments/{department_id}` | Replace department fields | `department_name` (required), `description` (optional or `null`); `department_id` is a positive integer path parameter |
| DELETE | `/departments/{department_id}` | Delete department (`204`) | None; deletion conflicts if employees are assigned |

### Employees

| Method | Route | Purpose | Request body |
|---|---|---|---|
| POST | `/employees` | Create employee (`201`) | `user_id`, `employee_code`, `first_name`, `last_name`, `email`, `department_id`, `designation`, `joining_date`; optional `phone_number` |
| GET | `/employees` | List employees with department details | None |
| GET | `/employees/{employee_id}` | Get employee by ID, including department summary | None; `employee_id` is a positive integer path parameter |
| PUT | `/employees/{employee_id}` | Replace employee fields | Employee create fields; `employee_id` is a positive integer path parameter |
| DELETE | `/employees/{employee_id}` | Delete employee (`204`) | None; `employee_id` is a positive integer path parameter |
| GET | `/employees/{employee_id}/projects` | List projects assigned to employee | None; `employee_id` is a positive integer path parameter |

`joining_date` is an ISO date such as `2024-01-15`. The referenced user and department must exist. Employee code, email, and user profile are unique.

### Projects

| Method | Route | Purpose | Request body |
|---|---|---|---|
| POST | `/projects` | Create project (`201`) | `project_name` (required); optional `description`, `start_date`, `end_date`; `status` defaults to `planned` |
| GET | `/projects` | List projects with assigned employee summaries | None |
| GET | `/projects/{project_id}` | Get project and assigned employee summaries | None; `project_id` is a positive integer path parameter |
| PUT | `/projects/{project_id}` | Replace project fields | Project create fields; `project_id` is a positive integer path parameter |
| DELETE | `/projects/{project_id}` | Delete project (`204`) | None; assignment rows are removed with the project |

Dates use ISO date format. If both dates are present, `end_date` cannot be earlier than `start_date`. The API accepts statuses `planned`, `active`, `on_hold`, `completed`, and `cancelled`.

### Employee-Project assignments

| Method | Route | Purpose | Request body |
|---|---|---|---|
| POST | `/projects/{project_id}/assign/{employee_id}` | Assign employee to project (`201`) | None; both path IDs must be positive integers |
| GET | `/projects/{project_id}/employees` | List project employees | None; `project_id` is a positive integer path parameter |
| DELETE | `/projects/{project_id}/assign/{employee_id}` | Remove assignment (`204`) | None; both path IDs must be positive integers |

Duplicate assignments return a conflict. Removing an assignment does not delete either related record.

### Health

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Return `{"status": "ok"}` |

## Database Schema

The SQLAlchemy models define five application tables. `alembic_version` is an additional Alembic tracking table, not an application entity.

| Table | Columns and constraints |
|---|---|
| `users` | `id` integer primary key; `name` varchar(150), `email` varchar(255), `password_hash` varchar(255), `role` varchar(50), `is_active` boolean, and `created_at` timezone-aware timestamp. Required fields are non-null. Email is unique. The application default role is `employee`; `is_active` defaults to `true`; `created_at` has a database `now()` default. |
| `departments` | `id` primary key; `department_name` varchar(150) required and unique; optional `description` text; required `created_at` timestamp with database `now()` default. |
| `employees` | `id` primary key; required `user_id` FK to `users.id` and unique (one employee profile per user); `employee_code` varchar(50) unique; `first_name` varchar(100); `last_name` varchar(100); `email` varchar(255) unique; optional `phone_number` varchar(30); required `department_id` FK to `departments.id`; `designation` varchar(120); `joining_date` date; and `created_at` timestamp with database `now()` default. |
| `projects` | `id` primary key; required unique `project_name` varchar(200); optional `description` text, `start_date` date, and `end_date` date; required `status` varchar(50), with an application default of `planned`. |
| `employee_projects` | `id` primary key; required `employee_id` FK to `employees.id`, `project_id` FK to `projects.id`, and `assigned_at` timestamp with database `now()` default. The pair `(employee_id, project_id)` is unique. |

The User-Employee relationship is one-to-zero-or-one in the schema: an employee must reference exactly one user, while a user can have no employee profile or one profile. Departments have many employees. Employees and projects are many-to-many through `employee_projects`. The User and assignment foreign keys cascade deletion; the employee department foreign key uses `RESTRICT`.

```mermaid
erDiagram
    USERS ||--o| EMPLOYEES : profile
    DEPARTMENTS ||--o{ EMPLOYEES : contains
    EMPLOYEES ||--o{ EMPLOYEE_PROJECTS : assigned
    PROJECTS ||--o{ EMPLOYEE_PROJECTS : includes

    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        string role
        boolean is_active
        datetime created_at
    }
    DEPARTMENTS {
        int id PK
        string department_name UK
        text description
        datetime created_at
    }
    EMPLOYEES {
        int id PK
        int user_id FK,UK
        string employee_code UK
        string first_name
        string last_name
        string email UK
        string phone_number
        int department_id FK
        string designation
        date joining_date
        datetime created_at
    }
    PROJECTS {
        int id PK
        string project_name UK
        text description
        date start_date
        date end_date
        string status
    }
    EMPLOYEE_PROJECTS {
        int id PK
        int employee_id FK
        int project_id FK
        datetime assigned_at
    }
```

The composite unique constraint on `employee_id` and `project_id` is a constraint on the pair, not a separate table column.

## Testing

Install the listed requirements and run the suite from the repository root:

```bash
python -m pytest -q
```

The API tests create an in-memory SQLite database, enable SQLite foreign-key enforcement, and override the application's database dependency. They do not use the configured PostgreSQL database. Relationship tests also use isolated SQLite metadata. A previously recorded full-suite run in this workspace reported **50 passed** with one Starlette/httpx TestClient deprecation warning. No claim is made here that the suite was rerun as part of this README update.

## Environment Variables

| Variable | Required by | Purpose |
|---|---|---|
| `DATABASE_URL` | Application settings | SQLAlchemy connection URL. In Docker, Compose sets this from `DOCKER_DATABASE_URL`; for local execution, it must point to a reachable PostgreSQL server. |
| `DOCKER_DATABASE_URL` | Docker Compose backend | URL passed to the backend. It must use host `db` and port `5432` inside the Compose network. |
| `DB_NAME` | Docker Compose database service | Initial database name and URL database component. |
| `DB_USER` | Docker Compose database service | PostgreSQL service user and URL user component. |
| `DB_PASSWORD` | Docker Compose database service | PostgreSQL service password and URL password component. |
| `DB_HOST_PORT` | Docker Compose, optional | Host-side PostgreSQL port; defaults to `5434`, mapped to container port `5432`. |
| `DB_HOST`, `DB_PORT` | `.env.example` only | Present in the sample, but not read by the application or current Compose file. Docker uses the fixed service host `db` and internal port `5432`. |

Never put actual credentials in tracked example files or documentation. Keep the real `.env` private and use placeholders in templates.

## Security Notes

- The root `.env` is ignored by `.gitignore`; keep it private and do not commit it.
- Database dumps, backups, and restore artifacts must not be committed. The repository ignore rules cover common dump/backup files.
- User passwords are stored as hashes and are not returned by user endpoints. The API currently has no authentication or authorization, so it should not be exposed as a protected production service.
- The current `.env.example` appears to contain a non-placeholder database password. Replace it with a placeholder before sharing or committing the file, and rotate the credential if it is real. The sample also needs a `DOCKER_DATABASE_URL` entry for the current Compose backend configuration.
- Avoid sharing terminal output from commands that render resolved Compose environment values.

## Planned Improvements

These are potential future tasks, not implemented features:

- Add authentication and authorization before exposing the API beyond a trusted development environment.
- Sanitize `.env.example` and validate Compose environment configuration before startup.
- Add pagination and filtering to collection endpoints.
- Add PostgreSQL-backed integration tests in addition to isolated SQLite tests.
- Add CI checks for formatting, linting, and migrations.

## Author and License

**Author:** Askar Ali  
**License:** No license has been specified.
