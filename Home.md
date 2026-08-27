# IndoorNav — Project Wiki

Indoor navigation platform for sighted and visually impaired users in
large buildings. Generates 3D maps from CCTV footage *and*
user-submitted photos using SpatialLM, locates users indoors via GPS +
RPi WiFi floor markers, and includes a shop-owner deals dashboard for
mall tenants.

**Scope changed significantly from the original plan below** — see
[docs/adr/](../blob/main/docs/adr/) in the repo for the full, current
set of architecture decisions. The decisions list on this page is kept
for history; ADR-004 in the repo supersedes the positioning decision
below.

## Quick links

| Section | Description |
|---------|-------------|
| [Architecture](Architecture) | System design and component overview |
| [Setup — Local dev](Setup-Local) | Run the full stack on your machine |
| [Setup — Edge agent on RPi](Setup-Edge-RPi) | Install edge agent at a building |
| [Setup — AWS deployment](Setup-AWS) | Deploy backend to cloud |
| [API reference](API-Reference) | Backend and edge agent endpoints |
| [Decision log (ADRs)](ADR-Log) | Why we made key technical choices |
| [Runbooks](Runbooks) | How to trigger scans, roll back maps, recover jobs |

## Phase status

| Phase | Focus | Status |
|-------|-------|--------|
| Phase 1 | Edge agent + 3D mapping | In progress |
| Phase 2 | Navigation graph + mobile app | Not started |
| Phase 3 | Visually impaired UX + audio | Not started |
| Phase 4 | Multi-building + versioning | Not started |

## Team

| Person | Role |
|--------|------|
| Victoria Mwaura | ML Engineer + Edge Dev |
| Wilson Kinyanjui | Backend + ML |
| Philip Otieno | Frontend (React/Next.js) + partial Backend |
| Bravon Orwa | Backend |
| Arnold Thiong'o | QA |

## Decisions made so far

See [docs/adr/](../blob/main/docs/adr/) in the repo for full context on
each of these — this list is a quick index, not the source of truth.

- **Monorepo** — single GitHub repo, separate deployments per component (ADR-001)
- **SpatialLM-Llama-1B** — best quality/size trade-off for indoor scene understanding (ADR-002)
- **COLMAP** — SfM reconstruction from CCTV *and* user-submitted photo frames (ADR-003)
- **GPS + WiFi RSSI trilateration via RPi floor markers** — indoor positioning, reliable for floor detection, not for step-level precision (ADR-004, supersedes the original QR + WiFi fingerprinting decision)
- **Neo4j** — graph database for room-to-room navigation (Phase 2) (ADR-005)
- **Person de-identification** — blur/remove people from every frame before reconstruction, for both privacy and reconstruction quality (ADR-006)
- **Automated redundancy + gap detection** — dedicated Phase 1 model to clean up overlapping camera views and flag uncaptured areas (ADR-007)
- **Shop-owner dashboard** — built into the existing admin Next.js app, admin-invited onboarding, not a separate app (ADR-008)
- **Structured deals data model** — discount/category/dates as real fields, not free text (ADR-009)
