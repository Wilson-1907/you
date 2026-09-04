# Phase 1 Onboarding & Task Breakdown

Team, schedule, and onboarding checklist for **Phase 1 — Edge + Mapping**.
Start date: **Monday, Aug 31, 2026**.

## ⚠️ Read this first: the critical-path risk

**Phase 1 scope grew heavily** after recent architectural rescopes (see updated `docs/adr/`):

- Person de-identification (ADR-006)
- Automated redundancy/gap detection (ADR-007)
- Shop-owner dashboard & structured deals (ADR-008, ADR-009)
- Infrastructure overhauls: Polyrepo split (ADR-010) and replacing Neo4j with PostGIS/pgRouting (ADR-011).

Originally scoped for a larger team, this phase is now being executed entirely by Toriee and Philip. The critical path depends on ML pipeline stability and FastAPI/React integration velocity. Rigid weekly estimates are replaced with dependency-based sequencing.

## Team roster

| Person                                 | Role(s)                | Primary tracks                                                                                        |
| -------------------------------------- | ---------------------- | ----------------------------------------------------------------------------------------------------- |
| Victoria Mwaura (Toriee / `@torieeee`) | ML Engineer + Edge Dev | `edge-agent`; `ml-pipeline` (SpatialLM inference, map generation, COLMAP, de-identification)          |
| Philip Otieno (`@reez-code`)           | Full-Stack Engineer    | `backend` (FastAPI, PostGIS, pgRouting); `frontend` (React admin & shop dashboards); QA & Integration |

## Action items & Status (End of Week 1 - Sep 4)

These are the core blockers and setup tasks. Since we started Aug 31, some are already in flight:

- [ ] **AWS account + S3 bucket** — needed for edge-agent frame uploads and ML point-cloud storage.
  - _Unblock workaround:_ develop against **MinIO** (S3-compatible, runs in docker-compose) locally and swap the endpoint for real S3 later.
- [ ] **RPi + test camera** (Hikvision or generic RTSP/ONVIF) — physical hardware Toriee needs to validate the edge-agent drivers against reality.
- [x] **GPU/compute for SpatialLM** — confirmed ready. (Toriee: document access details in the wiki).
- [x] **CODEOWNERS update** — Configured to route backend reviews to `@reez-code` and ML/Edge/Infra to `@torieeee`.
- [x] **Database Schema Foundation** — Week 1 backend DBML (Spatial Graph + Identity/Business domains) is locked in.
- [ ] **Create the rescoped GitHub issues** — align tickets with the new ADRs.

## Shared Setup

1. Clone `indoornav-core` (backend repo) and `indoornav-frontend` (React repo) — _See ADR-010 Polyrepo_.
2. Read `README.md` and the [wiki](../../wiki) (`Home.md` — architecture, decisions made, phase status).
3. Install Docker + Docker Compose. From `indoornav-core/infra/`, run `docker-compose up` — confirm `backend` (port 8000), `db` (Postgres 15/PostGIS), and `redis` boot cleanly.
4. Setup Python environments for `apps/backend`, `apps/edge-agent`, `apps/ml-pipeline` with Python 3.11, `ruff`, and `pytest`:
   ```bash
   cd apps/<app>
   pipenv install --dev
   pytest tests/ -v
   ruff check .
   ```
