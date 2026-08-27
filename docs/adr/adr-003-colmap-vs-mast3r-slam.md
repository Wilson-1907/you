# ADR-003: COLMAP for structure-from-motion

## Context
Two candidate approaches for reconstructing a 3D point cloud from CCTV and
user-submitted photos: classical COLMAP (feature extraction → matching →
mapping → dense reconstruction) and the newer MASt3R-SLAM (learned,
faster, less mature tooling).

## Decision
Use COLMAP for Phase 1. It's slower but has stable, well-documented CLI
tooling and predictable failure modes — important while the team is still
building confidence in the rest of the pipeline. MASt3R-SLAM stays a
candidate for a later optimization pass if COLMAP's runtime becomes a
bottleneck at multi-building scale (Phase 4).

## Consequences
- COLMAP runs as a CLI wrapper in `apps/ml-pipeline`, taking frames from
  S3 and producing a dense `.ply` uploaded back to S3.
- Multiple independent capture sources (fixed CCTV *and* user-submitted
  photos, per the mapping pipeline's expanded scope) both feed COLMAP as
  plain frame sets — COLMAP doesn't need to know which source a frame came
  from, only its position/orientation metadata where available.
- Runtime scales with frame count and building size; this is the
  reconstruction step most likely to need the person de-identification
  step (ADR-006) run *before* it, since COLMAP shouldn't be reconstructing
  people as scene geometry.
