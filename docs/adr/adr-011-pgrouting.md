# ADR-011: PostGIS and pgRouting replacing Neo4j for navigation graph

## Context

ADR-005 originally proposed Neo4j for computing shortest-path routes between rooms. However, introducing Neo4j requires operating a second database engine, building complex synchronization logic between the relational data (rooms/shops) and the graph data, and managing distributed transactions.

## Decision

Drop Neo4j entirely. We will use PostGIS combined with the `pgRouting` extension natively within PostgreSQL. The `nodes` and `edges` tables will store the spatial graph using PostGIS `geometry` columns.

## Consequences

- **Pros:** Massively simplified infrastructure (a single database engine). Zero data synchronization lag. We can join spatial routing queries directly with business logic in a single SQL call (e.g., "find the shortest path to a shop that is currently open").
- **Cons:** `pgRouting` queries can be computationally heavier than native Neo4j traversals, requiring strict indexing on the `source_node` and `target_node` columns.
