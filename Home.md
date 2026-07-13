# IndoorNav — Project Wiki

Indoor navigation platform for sighted and visually impaired users.
Generates 3D maps from CCTV footage using SpatialLM.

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
| @YOUR_GITHUB_USERNAME | Lead engineer |

## Decisions made so far

- **Monorepo** — single GitHub repo, separate deployments per component
- **SpatialLM-Llama-1B** — best quality/size trade-off for indoor scene understanding
- **COLMAP + MASt3R-SLAM** — SfM reconstruction from CCTV frames
- **QR codes + WiFi fingerprinting** — layered positioning, no BLE beacon dependency at pilot stage
- **Neo4j** — graph database for room-to-room navigation (Phase 2)
