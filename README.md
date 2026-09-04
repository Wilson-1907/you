# IndoorNav Core

Indoor navigation platform for sighted and visually impaired users in large buildings (malls, campuses, hospitals). Builds 3D maps from CCTV footage _and_ user-submitted photos using SpatialLM, locates users indoors via GPS + RPi WiFi floor markers, and provides turn-by-turn audio and visual navigation natively computed via pgRouting.

> **Note:** This repository (`indoornav-core`) houses the backend, ML pipeline, and edge agents. The client-side applications (admin map editor, shop-owner deals dashboard, and mobile app) have been migrated to the standalone `indoornav-frontend` repository (see ADR-010).

See [docs/adr/](docs/adr/) for the full set of architecture decisions. Several decisions (positioning, capture pipeline, polyrepo split, and PostGIS routing) were revised after the initial monorepo setup.

## Project structure

```text
indoornav-core/
├── apps/
│   ├── edge-agent/        ← CCTV capture + RPi WiFi floor markers, runs on RPi
│   ├── backend/           ← FastAPI backend, PostGIS DB logic, job queue, deals API
│   └── ml-pipeline/       ← SpatialLM, 3D reconstruction, de-identification,
│                            redundancy/gap detection (see ADR-006, ADR-007)
├── infra/
│   └── docker-compose.yml ← Run the local database and Redis stack
├── docs/
│   ├── adr/               ← Architecture decision records (source of truth)
│   ├── database-schema.md ← Core PostgreSQL/PostGIS relational schema
│   └── onboarding.md      ← Team roster, task breakdown, timeline
└── scripts/               ← One-time GitHub setup scripts
```

## Local Development (Backend)

The `apps/backend/` service uses `pipenv` for deterministic dependency management. It requires **Python 3.12**.

To spin up the local development environment:

```bash
cd apps/backend
pipenv install --dev
pipenv shell
```

Once inside the `pipenv shell`, you will have access to all CLI tools like `uvicorn`, `alembic`, and `pytest`.

## Phases

Phase 1 grew significantly after the positioning/mapping/shop-dashboard scope was added. See `docs/onboarding.md` for the current estimates.

| Phase | Focus                                                                                     | Duration                 |
| ----- | ----------------------------------------------------------------------------------------- | ------------------------ |
| 1     | Edge agent + 3D mapping (CCTV + user photos, de-identification, redundancy/gap detection) | 8 weeks (under revision) |
| 2     | PostGIS Navigation graph + RPi positioning + Deals API                                    | 6 weeks (under revision) |
| 3     | Visually impaired UX + audio (landmark-relative guidance — see ADR-004's accuracy caveat) | 4 weeks                  |
| 4     | Multi-building + versioning                                                               | 4 weeks                  |

## Docs

See the [Wiki](../../wiki) for setup guides and API reference, and [docs/adr/](docs/adr/) for why things are built the way they are.
