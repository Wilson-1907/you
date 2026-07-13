#!/bin/bash
set -e
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
echo "Creating milestones on: $REPO"

gh api repos/$REPO/milestones --method POST \
  -f title="Phase 1 - Edge + Mapping" \
  -f description="Edge agent, CCTV drivers, COLMAP, SpatialLM, admin floorplan labelling" \
  -f due_on="2026-05-23T00:00:00Z" \
  -f state="open"

gh api repos/$REPO/milestones --method POST \
  -f title="Phase 2 - Navigation + Mobile" \
  -f description="Neo4j room graph, A* routing, React Native app, QR scanning, WiFi fingerprinting" \
  -f due_on="2026-07-04T00:00:00Z" \
  -f state="open"

gh api repos/$REPO/milestones --method POST \
  -f title="Phase 3 - Accessibility" \
  -f description="VoiceOver/TalkBack, audio turn-by-turn, screen reader compliance" \
  -f due_on="2026-08-01T00:00:00Z" \
  -f state="open"

gh api repos/$REPO/milestones --method POST \
  -f title="Phase 4 - Multi-building" \
  -f description="Map versioning, Dahua + ONVIF drivers, multi-building dashboard, re-scan triggering" \
  -f due_on="2026-08-29T00:00:00Z" \
  -f state="open"

echo "Done."
gh api repos/$REPO/milestones --jq '.[] | "ID: \(.number) - \(.title)"'
