#!/bin/bash
set -e
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
echo "Creating labels on: $REPO"

# Delete GitHub defaults that pollute the label list
for label in "bug" "documentation" "duplicate" "enhancement" \
             "good first issue" "help wanted" "invalid" \
             "question" "wontfix"; do
  gh label delete "$label" --repo "$REPO" --yes 2>/dev/null || true
done

# Type
gh label create "type:bug"      --color "E24B4A" --repo "$REPO" --force
gh label create "type:feature"  --color "1D9E75" --repo "$REPO" --force
gh label create "type:task"     --color "378ADD" --repo "$REPO" --force
gh label create "type:docs"     --color "B4B2A9" --repo "$REPO" --force
gh label create "type:infra"    --color "7F77DD" --repo "$REPO" --force

# Phase
gh label create "phase:1"       --color "085041" --repo "$REPO" --force
gh label create "phase:2"       --color "0C447C" --repo "$REPO" --force
gh label create "phase:3"       --color "712B13" --repo "$REPO" --force
gh label create "phase:4"       --color "3C3489" --repo "$REPO" --force

# Priority
gh label create "priority:critical" --color "E24B4A" --repo "$REPO" --force
gh label create "priority:high"     --color "EF9F27" --repo "$REPO" --force
gh label create "priority:medium"   --color "378ADD" --repo "$REPO" --force
gh label create "priority:low"      --color "B4B2A9" --repo "$REPO" --force

# Component
gh label create "component:edge-agent"      --color "0F6E56" --repo "$REPO" --force
gh label create "component:backend"         --color "534AB7" --repo "$REPO" --force
gh label create "component:ml-pipeline"     --color "534AB7" --repo "$REPO" --force
gh label create "component:admin-dashboard" --color "993C1D" --repo "$REPO" --force
gh label create "component:mobile-app"      --color "185FA5" --repo "$REPO" --force
gh label create "component:positioning"     --color "B5461C" --repo "$REPO" --force
gh label create "component:infra"           --color "5F5E5A" --repo "$REPO" --force

echo "All labels created."
