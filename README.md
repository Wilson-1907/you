# IndoorNav

Indoor navigation platform for sighted and visually impaired users.
Generates 3D maps of buildings from CCTV footage using SpatialLM,
then provides turn-by-turn audio and visual navigation.

## Project structure

```
indoornav/
├── apps/
│   ├── edge-agent/        ← CCTV capture, runs on RPi (Week 1)
│   ├── backend/           ← Cloud API and job queue (Week 1)
│   └── ml-pipeline/       ← SpatialLM and 3D reconstruction (Week 2)
├── packages/
│   └── shared/            ← Shared types and map schema
├── infra/
│   └── docker-compose.yml ← Run the full stack locally
└── scripts/               ← One-time GitHub setup scripts
```

## Phases

| Phase | Focus | Duration |
|-------|-------|----------|
| 1 | Edge agent + 3D mapping | 8 weeks |
| 2 | Navigation graph + mobile app | 6 weeks |
| 3 | Visually impaired UX + audio | 4 weeks |
| 4 | Multi-building + versioning | 4 weeks |

## Docs

See the [Wiki](../../wiki) for setup guides, API reference, and architecture decisions.
