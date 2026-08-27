# ADR-007: Automated redundancy removal for overlapping camera views

## Context
Multiple CCTV cameras (and now user-submitted photos, per the expanded
capture scope) frequently cover overlapping areas of the same space. Fed
directly into COLMAP, this produces duplicated/inconsistent geometry
where views converge — a materially messier point cloud than a single-
camera capture, and worse as more cameras and crowdsourced photos are
added. Separately, some areas may not be captured by any camera angle,
leaving silent gaps in the reconstruction.

## Decision
Build a dedicated model/pipeline step, run on COLMAP's output ahead of
SpatialLM, that:
1. Detects overlapping/duplicated regions across the merged point cloud
   (point cloud registration + duplicate/near-duplicate point removal —
   e.g. ICP-style registration and voxel-downsampling-based dedup as a
   starting approach) and collapses them to a single consistent region.
2. Detects low-density/empty regions bounded by otherwise-dense
   reconstruction — candidate "uncaptured area" gaps — and flags them as
   records the admin panel can surface for review (re-scan, or manual
   patch).

This is treated as **Phase 1, MVP-required** scope, not deferred — an
unclean map with duplicated geometry and silent gaps was judged not
viable to ship, even for a pilot.

## Consequences
- This is genuinely new, moderately experimental CV work with no existing
  issue coverage before this decision — budget real debugging time for it
  in the timeline, the same way COLMAP/SpatialLM integration already are.
- The admin panel needs new surface area beyond room labelling: tools to
  review/merge/accept redundancy-removal results, and a way to mark a
  flagged gap as "resolved" (re-scanned) vs. "acceptable as-is."
- Until this step is validated on real multi-camera + user-photo data,
  the admin's manual map-editing tools (merge/delete geometry by hand)
  remain the fallback — the automated model should reduce, not eliminate,
  the need for manual cleanup in Phase 1.
