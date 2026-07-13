# IndoorNav

Indoor navigation platform for sighted and visually impaired users.
Generates 3D maps of buildings from CCTV footage using SpatialLM,
then provides turn-by-turn audio and visual navigation.

## Project structure
apps/edge-agent/      # Runs on Raspberry Pi at each building
apps/backend/         # Cloud API (FastAPI + Celery)
apps/ml-pipeline/     # COLMAP + SpatialLM processing
packages/shared/      # Shared types and constants
infra/                # Docker and deployment config
docs/                 # Architecture docs
scripts/              # One-time setup scripts
## Phases

| Phase | Focus | Duration |
|-------|-------|----------|
| 1 | Edge agent + 3D mapping | 8 weeks |
| 2 | Navigation graph + mobile app | 6 weeks |
| 3 | Visually impaired UX + audio | 4 weeks |
| 4 | Multi-building + versioning | 4 weeks |

## Docs

See the [Wiki](../../wiki) for setup guides, API reference, and architecture decisions.
