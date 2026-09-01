# ADR-005: Neo4j for room-to-room navigation graph

**Status:** Superseded by ADR-011

## Context

Once rooms are segmented and labelled (Phase 1), Phase 2 needs to compute
routes between them — a graph problem (rooms/junctions as nodes, walkable
connections as edges), not a relational one.

## Decision

Use Neo4j for the navigation graph, queried via A\* (or equivalent
shortest-path) for route computation. The relational Postgres schema
(ADR-001's `apps/backend`) remains the source of truth for
buildings/scans/rooms/labels; the graph is derived from it, not a
replacement for it.

## Consequences

- Adds a second datastore to operate (Postgres + Neo4j), with a sync step
  (rebuild/update the graph when room labels or the floorplan change —
  already anticipated by the existing "Label change triggers map graph
  rebuild" acceptance criterion on the room labelling API).
- Floor-to-floor connections (stairs, elevators) need explicit edges in
  the graph — worth flagging as its own modeling decision when Phase 2
  starts, not assumed here.
- The positioning system (ADR-004) feeds "current node" into this graph
  for routing; given ADR-004's accuracy caveats, routing should snap to
  the nearest known room/junction rather than trusting raw coordinates.
