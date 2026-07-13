#!/bin/bash
set -e
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
echo "Creating Phase 1 issues on: $REPO"

# Get milestone number for Phase 1
M1=$(gh api repos/$REPO/milestones --jq '.[] | select(.title | startswith("Phase 1")) | .number')
echo "Phase 1 milestone number: $M1"

create_issue() {
  local title="$1"
  local labels="$2"
  local body="$3"
  gh issue create \
    --repo "$REPO" \
    --title "$title" \
    --label "$labels" \
    --milestone "$M1" \
    --body "$body"
  sleep 1  # avoid rate limiting
}

# Infra
create_issue \
  "Set up monorepo structure and docker-compose" \
  "type:task,phase:1,component:infra,priority:critical" \
  "Create apps/, packages/, infra/ folders. docker-compose.yml runs backend + redis locally. Acceptance criteria:
- [ ] All folders exist and are tracked by git
- [ ] docker-compose up starts backend and redis without errors
- [ ] README documents the structure"

create_issue \
  "Set up ruff, pytest, pyproject.toml for all Python apps" \
  "type:task,phase:1,component:infra,priority:high" \
  "Each app in apps/ needs its own pyproject.toml with ruff and pytest configured. Acceptance criteria:
- [ ] ruff check passes on all three apps
- [ ] pytest runs without import errors on all three apps
- [ ] CI workflow passes"

# Edge agent
create_issue \
  "Implement Hikvision ISAPI camera driver" \
  "type:task,phase:1,component:edge-agent,priority:critical" \
  "Driver must authenticate via ISAPI, trigger snapshot on all channels, save frames to /tmp/scan/{camera_id}/. Acceptance criteria:
- [ ] Authenticates with username/password
- [ ] Captures one frame per channel
- [ ] Frames saved as JPEG with timestamp in filename
- [ ] Unit test with mocked HTTP responses passes"

create_issue \
  "Implement RTSP frame capture driver" \
  "type:task,phase:1,component:edge-agent,priority:critical" \
  "Use OpenCV to pull frames from RTSP streams. Configurable FPS and duration. Acceptance criteria:
- [ ] Connects to rtsp:// URL
- [ ] Captures N frames at configured interval
- [ ] Handles connection timeout gracefully
- [ ] Unit test passes"

create_issue \
  "Implement camera driver registry and unified capture interface" \
  "type:task,phase:1,component:edge-agent,priority:high" \
  "Abstract base class CameraDriver with capture_frames() method. Registry selects driver from config. Acceptance criteria:
- [ ] CameraDriver ABC defined in camera_drivers/base.py
- [ ] HikvisionDriver and RtspDriver both implement it
- [ ] Registry loads correct driver based on config type field
- [ ] Integration test covers both drivers"

create_issue \
  "Build scan trigger HTTP endpoint on edge agent" \
  "type:task,phase:1,component:edge-agent,priority:high" \
  "FastAPI POST /scan/trigger. Accepts building_id, triggers capture on all cameras, returns job_id. Acceptance criteria:
- [ ] Endpoint returns 202 Accepted with job_id immediately
- [ ] Capture runs in background thread
- [ ] GET /scan/{job_id}/status returns pending/running/complete/failed
- [ ] API key auth required"

create_issue \
  "Frame upload from edge agent to S3" \
  "type:task,phase:1,component:edge-agent,priority:high" \
  "After capture, compress and upload frames to S3 under scans/{building_id}/{scan_id}/. Notify backend via webhook on completion. Acceptance criteria:
- [ ] All frames uploaded to correct S3 path
- [ ] Webhook POST sent to backend with scan_id and frame count
- [ ] Upload retries on transient failure (max 3 attempts)"

# ML pipeline
create_issue \
  "Integrate COLMAP for structure-from-motion" \
  "type:task,phase:1,component:ml-pipeline,priority:critical" \
  "Python wrapper around COLMAP CLI. Input: S3 frame folder. Output: dense .ply uploaded to S3. Acceptance criteria:
- [ ] colmap_runner.py downloads frames from S3
- [ ] Runs feature extraction, matching, mapping, dense reconstruction
- [ ] Uploads output .ply to S3 under maps/{scan_id}/pointcloud.ply
- [ ] Logs COLMAP stdout to CloudWatch"

create_issue \
  "Integrate SpatialLM-Llama-1B inference" \
  "type:task,phase:1,component:ml-pipeline,priority:critical" \
  "Run SpatialLM on .ply file. Parse output into structured JSON: walls[], doors[], windows[], objects[]. Acceptance criteria:
- [ ] spatiallm_runner.py downloads .ply from S3
- [ ] Runs inference with manycore-research/SpatialLM1.1-Llama-1B
- [ ] Output parsed into typed dataclasses
- [ ] JSON result saved to S3 and posted to backend API"

create_issue \
  "Room segmentation from SpatialLM wall output" \
  "type:task,phase:1,component:ml-pipeline,priority:high" \
  "Use Shapely to convert wall segments into closed room polygons. Output: rooms[] with polygon + centroid. Acceptance criteria:
- [ ] Wall segments converted to LineString objects
- [ ] Polygonize produces closed room regions
- [ ] Each room has centroid, area, and bounding box
- [ ] Handles open wall segments gracefully (logs warning, skips)"

create_issue \
  "OCR-based room auto-labelling from signage frames" \
  "type:task,phase:1,component:ml-pipeline,priority:medium" \
  "Run PaddleOCR on frames near each room centroid. Attach detected text as candidate label. Acceptance criteria:
- [ ] Frames spatially matched to rooms using camera position metadata
- [ ] PaddleOCR extracts text from relevant frames
- [ ] Candidate labels stored on room record in DB
- [ ] Confidence score stored alongside label"

# Backend
create_issue \
  "Design PostgreSQL schema: buildings, scans, rooms, maps" \
  "type:task,phase:1,component:backend,priority:critical" \
  "Tables: buildings, scans, map_versions, rooms, architectural_elements. Use Alembic for migrations. Acceptance criteria:
- [ ] All tables created via Alembic migration
- [ ] Foreign keys and indexes defined
- [ ] seed_data.py populates one test building
- [ ] Schema diagram in docs/"

create_issue \
  "Implement scan job API" \
  "type:task,phase:1,component:backend,priority:critical" \
  "POST /scans, GET /scans/{id}, GET /scans/{id}/status. Celery runs ML pipeline async. Acceptance criteria:
- [ ] POST /scans triggers edge agent and creates scan record
- [ ] Celery job polls edge agent then runs ML pipeline
- [ ] Status endpoint returns correct state at each stage
- [ ] Integration test covers full job lifecycle"

create_issue \
  "Room labelling API" \
  "type:task,phase:1,component:backend,priority:high" \
  "GET /maps/{id}/rooms returns rooms with candidate labels. PATCH /rooms/{id}/label saves confirmed label. Acceptance criteria:
- [ ] GET returns polygon, centroid, candidate_labels, confirmed_label
- [ ] PATCH validates input and updates DB
- [ ] Label change triggers map graph rebuild task
- [ ] Auth required (admin JWT)"

# Admin dashboard
create_issue \
  "Build floorplan viewer with room polygon overlay" \
  "type:task,phase:1,component:admin-dashboard,priority:high" \
  "Next.js page rendering 2D floorplan. Rooms as clickable SVG polygons. Acceptance criteria:
- [ ] Floorplan image loaded from map API
- [ ] Room polygons rendered as SVG overlay
- [ ] Click on polygon highlights it and opens side panel
- [ ] Loads in under 2 seconds on standard connection"

create_issue \
  "Room label editor UI" \
  "type:task,phase:1,component:admin-dashboard,priority:high" \
  "Side panel on room click: shows OCR candidate labels + free text. Save calls PATCH /rooms/{id}/label. Acceptance criteria:
- [ ] Candidate labels shown as clickable chips
- [ ] Free text input for custom label
- [ ] Save button calls API and shows success/error toast
- [ ] Panel closes after successful save"

create_issue \
  "Scan trigger UI" \
  "type:task,phase:1,component:admin-dashboard,priority:medium" \
  "Button that calls edge agent scan endpoint. Shows real-time job status. Acceptance criteria:
- [ ] Trigger button calls POST /scans
- [ ] Status polling every 5 seconds
- [ ] Progress shown as step indicator: capturing → reconstructing → analysing → done
- [ ] Error state shown clearly with retry option"

# Docs
create_issue \
  "Write edge agent RPi setup guide" \
  "type:docs,phase:1,priority:medium" \
  "Wiki page: flash RPi, install edge agent, configure cameras, register with backend. Acceptance criteria:
- [ ] New team member can set up RPi from scratch using only this guide
- [ ] All env variables documented with example values
- [ ] Troubleshooting section covers 3 most common errors"

create_issue \
  "Document architecture decisions ADR-001 to ADR-005" \
  "type:docs,phase:1,priority:low" \
  "ADR-001 Monorepo. ADR-002 SpatialLM model choice. ADR-003 COLMAP vs MASt3R-SLAM. ADR-004 Positioning strategy. ADR-005 Neo4j for navigation graph. Each ADR includes: context, decision, consequences."

echo ""
echo "All Phase 1 issues created."
gh issue list --repo "$REPO" --milestone "Phase 1 — Edge + Mapping" --json number,title \
  --jq '.[] | "#\(.number) \(.title)"'
