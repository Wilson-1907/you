#!/bin/bash
# Additive Phase 2 issues for RPi positioning and the shop-owner dashboard
# (see docs/adr/adr-004, adr-008, adr-009). Safe to run independently of
# the other issue-creation scripts.
set -e
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
echo "Creating Phase 2 rescope issues on: $REPO"

create_issue() {
  local title="$1"
  local labels="$2"
  local body="$3"
  gh issue create \
    --repo "$REPO" \
    --title "$title" \
    --label "$labels" \
    --milestone "Phase 2 - Navigation + Mobile" \
    --body "$body"
  sleep 1
}

# Positioning (ADR-004)
create_issue \
  "RPi WiFi floor-marker service" \
  "type:task,phase:2,component:positioning,priority:critical" \
  "RPi units broadcast as fixed WiFi reference points per floor. See docs/adr/adr-004-positioning.md — resolve the client-side vs. server-side trilateration open question before starting this.
Acceptance criteria:
- [ ] RPi advertises a discoverable WiFi signal at a fixed, known location
- [ ] Marker registers its building/floor/position with the backend on startup
- [ ] Signal strength is stable enough for repeated RSSI measurement (documented test)"

create_issue \
  "Indoor position trilateration service" \
  "type:task,phase:2,component:positioning,priority:critical" \
  "Compute floor + approximate position from RSSI readings against 3+ floor markers.
Acceptance criteria:
- [ ] Given 3+ marker RSSI readings, returns floor with high confidence
- [ ] Approximate (x, y) position returned with an accuracy/confidence value, not presented as exact
- [ ] Snaps to nearest known room/junction in the Neo4j graph rather than raw coordinates (per ADR-005)"

create_issue \
  "GPS-to-indoor positioning handoff" \
  "type:task,phase:2,component:mobile-app,priority:high" \
  "Mobile app switches from GPS routing (approaching the building) to indoor RSSI-based positioning on entry.
Acceptance criteria:
- [ ] Detects building entry (geofence or first marker signal) and switches positioning source
- [ ] No dead zone / jarring jump in the UI at handoff
- [ ] Falls back gracefully if indoor signal is temporarily lost"

# Shop-owner dashboard (ADR-008)
create_issue \
  "Shop-owner role and admin-invite flow" \
  "type:task,phase:2,component:admin-dashboard,priority:high" \
  "Admin links a shop-owner account to a labelled store record. Role-based access restricts shop owners to their own store's deals. See docs/adr/adr-008-shop-owner-dashboard.md.
Acceptance criteria:
- [ ] Admin can invite a shop owner by email, tied to a specific store record
- [ ] Shop-owner login sees only their own store's deals, not the admin map-editing surface
- [ ] No open self-serve signup path exists"

create_issue \
  "Deals schema and API" \
  "type:task,phase:2,component:backend,priority:high" \
  "Structured deals table (discount, category, dates, store_id) per docs/adr/adr-009-deals-data-model.md.
Acceptance criteria:
- [ ] deals table with FK to store/room record
- [ ] POST/GET/PATCH endpoints scoped to the authenticated shop owner's store
- [ ] Expired deals (end_date passed) excluded from active-deals queries automatically"

create_issue \
  "Shop-owner deals dashboard UI" \
  "type:task,phase:2,component:admin-dashboard,priority:high" \
  "Structured form (discount, category, date range) for shop owners to post/edit deals, built into the existing admin Next.js app.
Acceptance criteria:
- [ ] Date pickers and category select, not a free-text-only form
- [ ] Shows the shop owner their assigned store number/resident label (read-only, admin-set)
- [ ] Save/edit/delete a deal with validation on date range"

create_issue \
  "End-user deals feed" \
  "type:task,phase:2,component:mobile-app,priority:medium" \
  "Browsable/filterable deals feed in the end-user app, tied to labelled store positions on the map.
Acceptance criteria:
- [ ] Filter by category and \"active today\"
- [ ] Deal links to the store's position on the map/navigation flow
- [ ] Expired deals never appear"

echo ""
echo "All Phase 2 rescope issues created."
gh issue list --repo "$REPO" --milestone "Phase 2 - Navigation + Mobile" \
  --json number,title --jq '.[] | "#\(.number) \(.title)"'
