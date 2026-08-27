#!/bin/bash
# Additive Phase 1 issues from the rescoped mapping pipeline (see docs/adr/).
# Does NOT touch the original 19 issues from create_issues.sh — safe to run
# once even if that script already ran.
set -e
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
echo "Creating Phase 1 rescope issues on: $REPO"

create_issue() {
  local title="$1"
  local labels="$2"
  local body="$3"
  gh issue create \
    --repo "$REPO" \
    --title "$title" \
    --label "$labels" \
    --milestone "Phase 1 - Edge + Mapping" \
    --body "$body"
  sleep 1
}

# ML pipeline — de-identification, dedup, gap detection (ADR-006, ADR-007)
create_issue \
  "Person de-identification step in capture pipeline" \
  "type:task,phase:1,component:ml-pipeline,priority:critical" \
  "Detect and blur/remove identifiable people from every frame (CCTV and user-submitted) before it reaches COLMAP. See docs/adr/adr-006-person-deidentification.md.
Acceptance criteria:
- [ ] Runs on both CCTV frames and user-submitted photo uploads
- [ ] Faces/people blurred or removed, not just flagged
- [ ] Runs as a pipeline step ahead of COLMAP, not a manual/optional pass
- [ ] Measured impact on reconstruction quality documented (before/after comparison)"

create_issue \
  "Area-of-convergence detection and point cloud dedup" \
  "type:task,phase:1,component:ml-pipeline,priority:critical" \
  "Detect and collapse duplicated/overlapping geometry in the merged point cloud from multiple camera angles and user photos. See docs/adr/adr-007-area-of-convergence-dedup.md.
Acceptance criteria:
- [ ] Identifies overlapping regions across camera views in the COLMAP output
- [ ] Produces a single consistent region for overlapping geometry (registration + dedup)
- [ ] Runs before SpatialLM inference
- [ ] Before/after point count and visual diff logged for review"

create_issue \
  "Uncaptured area (gap) detection and flagging" \
  "type:task,phase:1,component:ml-pipeline,priority:high" \
  "Detect low-density/empty regions bounded by dense reconstruction and flag them as candidate gaps for admin review. See docs/adr/adr-007-area-of-convergence-dedup.md.
Acceptance criteria:
- [ ] Gaps stored as records with location/bounding info, not just logged
- [ ] Exposed via an API the admin dashboard can query
- [ ] False-positive rate documented against at least one real building scan"

# Backend — user photo upload, gap/dedup APIs
create_issue \
  "User-submitted photo upload API" \
  "type:task,phase:1,component:backend,priority:critical" \
  "Accept user-submitted photos for a building/scan, alongside the existing CCTV frame path, feeding the same S3/pipeline flow.
Acceptance criteria:
- [ ] POST endpoint accepts building_id + a batch of images
- [ ] Basic quality validation (min resolution, blur rejection) before accepting
- [ ] Uploaded frames land in the same S3 path convention as CCTV frames
- [ ] Rate-limited / auth-gated to prevent spam uploads"

create_issue \
  "Map gap and redundancy API" \
  "type:task,phase:1,component:backend,priority:high" \
  "Expose flagged gaps (from the gap-detection issue) and redundancy-removal results to the admin dashboard; allow admin to mark a gap resolved or acceptable.
Acceptance criteria:
- [ ] GET endpoint lists flagged gaps for a map version
- [ ] PATCH endpoint marks a gap resolved/acceptable
- [ ] Redundancy-removal results are queryable for admin review, not just applied silently"

# Admin dashboard — map editor tools
create_issue \
  "Map editor: redundancy merge and gap review tools" \
  "type:task,phase:1,component:admin-dashboard,priority:high" \
  "Extend the floorplan viewer with tools to review/accept automated redundancy removal and review flagged gaps (mark resolved or trigger a re-scan).
Acceptance criteria:
- [ ] Flagged gaps shown as an overlay on the floorplan viewer
- [ ] Admin can mark a gap resolved or acceptable-as-is
- [ ] Redundancy-removal regions are visually distinguishable, with an override to manually adjust
- [ ] Re-scan trigger for a gap reuses the existing scan trigger UI"

echo ""
echo "All Phase 1 rescope issues created."
gh issue list --repo "$REPO" --milestone "Phase 1 - Edge + Mapping" \
  --json number,title --jq '.[] | "#\(.number) \(.title)"'
