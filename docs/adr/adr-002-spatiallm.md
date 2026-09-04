# ADR-002: SpatialLM-Llama-1B for 3D scene understanding

## Context
Raw point clouds from structure-from-motion (ADR-003) are unstructured —
just points in space. We need walls, doors, windows, and object detection
to turn that into a navigable, labellable floorplan.

## Decision
Run SpatialLM-Llama-1B inference on the reconstructed point cloud, parsing
its output into typed records: `walls[]`, `doors[]`, `windows[]`,
`objects[]`. Chosen over larger SpatialLM variants for the quality/size
trade-off — it runs on more modest GPU hardware while still handling
typical indoor commercial-building layouts.

## Consequences
- Inference needs GPU access (see the team's onboarding doc for current
  provisioning status).
- Output quality depends on point cloud density, which depends on capture
  coverage — thin/occluded areas produce weaker wall detection. This
  motivates the gap-detection work in ADR-007.
- SpatialLM's output feeds room segmentation (Shapely polygon extraction
  from wall segments) and, downstream, OCR-based room labelling.
