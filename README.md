# IndoorNav Core

Indoor navigation platform for sighted and visually impaired users in large buildings (malls, campuses, hospitals). Builds 3D maps from CCTV footage _and_ user-submitted photos using SpatialLM, locates users indoors via GPS + RPi WiFi floor markers, and provides turn-by-turn audio and visual navigation natively computed via PostGIS/pgRouting.

> **Note:** This repository (`indoornav-core`) houses the backend, ML pipeline, and edge agents. The client-side applications (admin map editor, shop-owner deals dashboard, and mobile app) have been migrated to the standalone `indoornav-frontend` repository (see ADR-010).

See [docs/adr/](docs/adr/) for the full set of architecture decisions. Several decisions (positioning, capture pipeline, polyrepo split, PostGIS routing, and pgvector search) were revised after the initial monorepo setup.

## Project structure

    indoornav-core/
    ├── apps/
    │   ├── edge-agent/        ← CCTV capture + RPi WiFi floor markers, runs on RPi
    │   ├── backend/           ← FastAPI, PostGIS, pgRouting, pgvector AI search, Celery
    │   └── ml-pipeline/       ← SpatialLM, 3D reconstruction, de-identification,
    │                            redundancy/gap detection (see ADR-006, ADR-007)
    ├── infra/
    │   └── docker-compose.yml ← Run the local database (Postgres 15/PostGIS) and Redis stack
    ├── docs/
    │   ├── adr/               ← Architecture decision records (source of truth)
    │   ├── database-schema.md ← Core PostgreSQL/PostGIS relational schema (locked Week 1)
    │   └── onboarding.md      ← Team roster, task breakdown, execution sequence
    └── scripts/               ← One-time GitHub setup scripts

## Local Development (Backend)

The `apps/backend/` service uses `pipenv` for deterministic dependency management. It requires **Python 3.12**.

To spin up the local development environment:

```bash
cd apps/backend
cp .env.example .env
pipenv install --dev
pipenv shell
```

Once inside the `pipenv shell`, you will have access to all CLI tools like `uvicorn`, `alembic`, `pytest`, and `ruff`.

## Running the Server

Once your environment is set up and the database is configured, you can start the FastAPI development server:

```bash
cd apps/backend
pipenv run uvicorn src.main:app --reload
```

The API will be available at:

- **Health Check:** [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
- **Swagger UI (Interactive Docs):** [http://127.0.0.1:8000/api/v1/docs](http://127.0.0.1:8000/api/v1/docs)
- **OpenAPI Schema:** [http://127.0.0.1:8000/api/v1/openapi.json](http://127.0.0.1:8000/api/v1/openapi.json)

## Database Setup & Migrations

This project uses PostgreSQL with **PostGIS** and **pgvector** extensions.

### 1. Initial Setup

Alembic cannot create the database itself. You must create it manually in PostgreSQL before running migrations:

```bash
sudo -i -u postgres psql
CREATE DATABASE indoor_nav_db OWNER indoornav;
```

### 2. Environment Variables (.env)

When setting `DATABASE_URL` in your copied `.env` file, **do not** use angle brackets (`< >`). If your password contains a `%` sign, it is handled safely by our `env.py` configuration, but avoid using unescaped URL-encoded strings directly in the `.env` file to prevent `configparser` crashes.

```env
# Correct format:
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/indoor_nav_db
```

### 3. Running Migrations (CRITICAL: GeoAlchemy2 Quirks)

To apply the current schema:

```bash
alembic upgrade head
```

**⚠️ Autogenerate Warning for Future Migrations:**
When running `alembic revision --autogenerate`, you **must** manually inspect the generated file before upgrading:

1. **Spatial Indexes:** GeoAlchemy2 automatically generates GiST indexes for `Geometry` columns. Alembic will try to explicitly create them again, causing a `DuplicateTableError`. Delete the redundant `op.create_index()` calls for spatial columns.
2. **spatial_ref_sys:** Alembic will attempt to drop the internal `spatial_ref_sys` table. You must delete `op.drop_table('spatial_ref_sys')` from the upgrade script.
3. **Custom Triggers:** If you add a new table with an `updated_at` column, you must manually append the `set_updated_at()` trigger execution to the upgrade/downgrade scripts.

## Phases

Phase 1 scope grew heavily after the positioning/mapping/shop-dashboard rescope, absorbing ~64 dev-days of work across a two-person team. See `docs/onboarding.md` for the current dependency-based execution sequence.

| Phase | Focus                                                                                     | Status          |
| ----- | ----------------------------------------------------------------------------------------- | --------------- |
| 1     | Edge agent + 3D mapping (CCTV + user photos, de-identification, redundancy/gap detection) | **In Progress** |
| 2     | PostGIS Navigation graph + RPi positioning + Deals API + pgvector semantic search         | Pending         |
| 3     | Visually impaired UX + audio (landmark-relative guidance — see ADR-004's accuracy caveat) | Pending         |
| 4     | Multi-building + versioning                                                               | Pending         |

## Docs

See the [Wiki](../../wiki) for setup guides and API reference, and [docs/adr/](docs/adr/) for why things are built the way they are.
