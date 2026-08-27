# IndoorNav

Indoor navigation platform for sighted and visually impaired users in
large buildings (malls, campuses, hospitals). Builds 3D maps from CCTV
footage *and* user-submitted photos using SpatialLM, locates users indoors
via GPS + RPi WiFi floor markers, and provides turn-by-turn audio and
visual navigation. Also includes a shop-owner dashboard for mall tenants
to advertise daily deals against their admin-assigned store listing.

See [docs/adr/](docs/adr/) for the full set of architecture decisions —
start there before assuming the original Phase 1 scope is still current;
several decisions (positioning, capture pipeline, admin scope) were
revised after the initial monorepo setup.

## Project structure

```
indoornav/
├── apps/
│   ├── edge-agent/        ← CCTV capture + RPi WiFi floor markers, runs on RPi
│   ├── backend/           ← Cloud API, job queue, deals API
│   ├── ml-pipeline/       ← SpatialLM, 3D reconstruction, de-identification,
│   │                         redundancy/gap detection (see ADR-006, ADR-007)
│   └── admin-dashboard/   ← Map editor, room/store labelling, and the
│                             shop-owner deals dashboard (see ADR-008)
├── packages/
│   └── shared/            ← Shared types and map schema
├── infra/
│   └── docker-compose.yml ← Run the full stack locally
├── docs/
│   ├── adr/                ← Architecture decision records (source of truth)
│   └── onboarding.md       ← Team roster, task breakdown, timeline
└── scripts/                ← One-time GitHub setup scripts (labels, milestones, issues)
```

`apps/admin-dashboard` doesn't exist as a scaffolded app yet — see
`docs/onboarding.md` for who's building it and when.

## Phases

Phase 1 grew significantly after the positioning/mapping/shop-dashboard
scope was added (see `docs/adr/`) — durations below are being revised;
see `docs/onboarding.md` for the current estimate.

| Phase | Focus | Duration |
|-------|-------|----------|
| 1 | Edge agent + 3D mapping (CCTV + user photos, de-identification, redundancy/gap detection, admin map editor) | 8 weeks (under revision) |
| 2 | Navigation graph + mobile app + RPi positioning + shop-owner dashboard | 6 weeks (under revision) |
| 3 | Visually impaired UX + audio (landmark-relative guidance — see ADR-004's accuracy caveat) | 4 weeks |
| 4 | Multi-building + versioning | 4 weeks |

## Docs

See the [Wiki](../../wiki) for setup guides and API reference, and
[docs/adr/](docs/adr/) for why things are built the way they are.
