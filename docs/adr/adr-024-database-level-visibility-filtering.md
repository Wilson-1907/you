# ADR 024: Database-Level Visibility Filtering for Read Operations

## Status

Accepted

## Context

Following the decision to implement Zero-Knowledge Visibility (ADR-023), our initial implementation required two database round-trips: one to fetch the resource, and a second to check the access junction table if the resource was marked private. For high-traffic read operations (like loading the map), this N+1 query pattern creates an unnecessary bottleneck and risks exhausting the database connection pool. Furthermore, pulling unauthorized data into application memory, even temporarily, is suboptimal for strict privacy.

## Decision

1. **Push Authorization to SQL:** Read-access authorization is pushed down to the database layer using `LEFT JOIN` operations.
2. **Single-Query Evaluation:** Postgres evaluates the `is_public` flag and the user's junction table presence simultaneously. If the resource is private and the user lacks access, the database engine returns `None`.
3. **Repository Method Split:** Repositories will maintain a raw `get_by_id` for internal service mutations (bypassing visibility), and a `get_visible_by_id` (or similar) that enforces this SQL-level authorization for all API-facing reads.

## Consequences

- **Positive:** Massive performance improvement; API reads resolve in exactly one database round-trip.
- **Positive:** Enhanced security; unauthorized data never enters the Python application's memory space.
- **Negative:** Business logic (authorization rules) is now partially coupled to the SQL queries in the repository layer, meaning unit testing visibility logic requires an active database session rather than simple mocked objects.
