# ADR-004: GPS + WiFi RSSI trilateration for indoor positioning

## Status
**Supersedes** the earlier decision recorded in the wiki decision log:
"QR codes + WiFi fingerprinting — layered positioning, no BLE beacon
dependency at pilot stage."

## Context
Users need to be located both approaching a building (outdoor) and while
moving through it (indoor, floor-aware). GPS alone doesn't penetrate
building interiors reliably. The project needs a floor-aware indoor
positioning signal that doesn't require BLE beacon hardware procurement.

## Decision
- **Outdoor / approach:** standard GPS, used to route the user to the
  building and hand off to indoor positioning on entry.
- **Indoor:** RPi units act as fixed WiFi access points ("floor markers"),
  placed at multiple points per floor. The user's phone measures RSSI
  (signal strength) from 3+ markers; the backend (or client) trilaterates
  an approximate position and, more reliably, the current floor.

This keeps the "no BLE dependency" property of the original decision
(RPi WiFi radios, not beacon hardware) while replacing QR-code manual
scanning with continuous ambient positioning.

## Consequences — read this before designing navigation UX
WiFi RSSI trilateration is **not precise**. Typical accuracy is 3–5m,
worse near metal fixtures, walls, or in crowded RF environments (a mall is
exactly that environment). This has a direct UX consequence:

- Floor detection (which of 3+ markers you're closest to) is reliable
  enough to trust.
- Room-level or "turn left in 3 steps" precision is **not** reliable from
  RSSI alone. Turn-by-turn guidance (Phase 3, accessibility-focused) must
  be designed around landmark-relative cues ("continue toward the food
  court entrance") rather than exact-distance cues, or it will
  systematically mislead visually-impaired users in exactly the scenario
  where correctness matters most.
- QR codes are not required by this decision, but remain available as an
  optional high-precision checkpoint (e.g. at elevator/stairwell
  entrances) if pilot testing shows RSSI-only accuracy is insufficient at
  decision points. Not scoped for Phase 1 or 2 unless testing demands it.

## Open question
Client-side trilateration (phone computes its own position from RSSI
readings) vs. server-side (RPi markers report detected phone probe
requests to the backend, which computes position) is not yet decided —
affects privacy posture (server-side means the backend tracks device MAC
addresses / probe requests) and offline behavior. Needs a decision before
the Phase 2 positioning work starts.
