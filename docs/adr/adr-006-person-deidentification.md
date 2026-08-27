# ADR-006: Person de-identification in the capture pipeline

## Context
Both capture sources (fixed CCTV and user-submitted photos) will
routinely include identifiable people — shoppers, staff, bystanders — in
a building the public occupies. Two independent problems follow from
that: legal/privacy exposure (recording and processing identifiable
people in a commercial building's interior, relevant under Kenya's Data
Protection Act among others), and reconstruction quality (moving people
are noise to a structure-from-motion pipeline that assumes a static
scene — COLMAP will happily "reconstruct" a person as if they were part
of the building).

## Decision
Add a de-identification step to the capture pipeline, run on every frame
**before** it reaches COLMAP (ADR-003): detect people, blur or remove
them from the frame. This runs on both CCTV frames and user-submitted
photos — the two capture paths converge into one pipeline at this point.

## Consequences
- Adds a processing step (and its own dependency — a lightweight face/
  person detector) to `apps/ml-pipeline`, upstream of the existing
  COLMAP integration issue.
- Should measurably *improve* reconstruction quality by removing moving-
  object noise, not just address privacy — worth validating during
  testing rather than treating purely as compliance overhead.
- Original (non-de-identified) frames should not be retained longer than
  necessary once de-identified copies exist — a data-retention policy
  question to settle before the first real building pilot, not purely an
  engineering one.
