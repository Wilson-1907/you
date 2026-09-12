# ADR 025: Strict Path-Based Hierarchy for Nested Resource Creation

## Status

Accepted

## Context

When creating nested resources (e.g., Floors belonging to Buildings, Nodes belonging to Floors), we must pass the parent's unique identifier to the backend. If this parent ID is included in the JSON body payload alongside the URL path (e.g., `POST /buildings/5/floors` with `{"building_id": 9}`), it creates a vulnerability where the URL and the payload mismatch. This forces the backend to write redundant validation logic to determine which ID to trust, or risks AI agents/clients accidentally inserting data into the wrong parent container.

## Decision

1. **Omit Parent IDs from Create Schemas:** Pydantic `Create` schemas for nested resources (e.g., `FloorCreate`, `NodeCreate`) must strictly omit the parent foreign key.
2. **URL Path Extraction:** Parent identifiers must be extracted exclusively from the RESTful URL path at the router level (e.g., `POST /buildings/{building_id}/floors`).
3. **Relational Exception:** Intersecting data models that link two existing resources, such as `EdgeCreate` (which connects `source_node_id` and `target_node_id`), must still accept those foreign keys in the JSON body, as they define relationships rather than strict parent-child containment.

## Consequences

- **Positive:** Eliminates URL-vs-Body mismatch vulnerabilities entirely.
- **Positive:** Creates an air-tight chain of custody that is safer for AI agents to interact with, reducing hallucination risks on foreign keys.
- **Positive:** Keeps Pydantic schemas cleaner and purely focused on the entity's intrinsic properties.
- **Negative:** Requires strict adherence to nested REST conventions in the FastAPI router design.
