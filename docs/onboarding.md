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
4. Setup Python environments for `apps/backend`, `apps/edge-agent`, `apps/ml-pipeline` with Python 3.12, `ruff`, and `pytest`:
   ```bash
   cd apps/<app>
   pipenv install --dev
   pytest tests/ -v
   ruff check .
   ```

---

## Victoria Mwaura (Toriee) — ML Engineer + Edge Dev

This track contains the phase's upstream blockers. The backend needs the edge-agent data contract before it can be trusted against real data.

**Execution Sequence:**

1. **Edge-Agent Foundation:** Hikvision ISAPI driver and RTSP driver. Use mocked/local-stream workarounds until hardware arrives.
2. **Scan Trigger & S3 Handoff:** Camera driver registry and frame upload to S3 + webhook. Getting this contract live unblocks COLMAP validations.
3. **De-identification & COLMAP (ADR-006):** Person de-identification step runs _first_ as a pre-processing step on frames, followed by COLMAP integration.
4. **Geometry & Gap Detection (ADR-007):** Area-of-convergence detection, point cloud dedup, and uncaptured area (gap) detection on the COLMAP `.ply` output.
5. **SpatialLM Inference:** SpatialLM-Llama-1B inference integration. Depends entirely on the clean, deduplicated `.ply` output.

---

## Philip Otieno (@reez-code) — Full-Stack Engineer

You own the FastAPI backend, PostGIS architecture, and the separate React repository (`indoornav-frontend`). Your architecture revolves around domain-driven spatial routing and multi-tenant business logic.

**Execution Sequence:**

1. **Schema & Scaffolding (Done Week 1):**
   - PostGIS schema design (`buildings`, `floors`, `nodes`, `edges`, `users`, `shops`, `tags`, `promotions`) is mapped.
   - Next: Execute Alembic migrations and Postgres triggers (`set_updated_at`).
   - Scaffold the React app in `indoornav-frontend` (ADR-010).
2. **Backend APIs (FastAPI):**
   - **Identity Domain:** Auth endpoints, JWT refresh token rotation with `family_id` revocation, OAuth integration.
   - **Spatial Graph Domain (ADR-011):** API for managing floors, nodes, and edges. Integrate `pgRouting` natively to calculate paths with accessibility/weight penalties (stairs vs. elevators).
   - **Business/POI Domain (ADR-009):** Endpoints for `shops`, owner-managed `tags`, operating hours, and structured `promotions`.
   - **AI Search Layer:** Implement `pgvector` semantic search for shop discovery.
3. **Frontend UI (`indoornav-frontend`):**
   - **Admin Map Tools (ADR-007):** Floorplan viewer mapping pixel-space nodes/edges (`SRID=0`) onto the floor images, with gap-review tools.
   - **Shop-Owner Dashboard (ADR-008):** Role-gated UI for store owners to manage tags, hours, and deals.
4. **End-to-End QA & Regression:**
   - Verify de-identification actually works on uploaded media.
   - Verify the `pgRouting` algorithm correctly avoids inaccessible edges when triggered.
   - Run a full regression: Admin dashboard map generation → spatial graph node/edge creation → store owner tags a POI/posts a deal → AI vector search successfully routes a user to that node.

## Definition of done for Phase 1

Phase 1 is done when the end-to-end regression (floorplan generated → PostGIS routing graph established → shops tagged with structured deals → AI search successfully routes across floors) passes, with accurate SpatialLM parsing and verifiable de-identification.
