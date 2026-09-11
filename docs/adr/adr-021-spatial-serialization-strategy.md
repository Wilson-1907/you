# ADR 021: Spatial Geometry Serialization Strategy

## Status

Accepted

## Context

The Spatial Graph Layer (`buildings`, `access_points`, `nodes`, `edges`) relies heavily on PostGIS geometries. The frontend mapping clients require these geometries in standard GeoJSON format. We must decide whether to parse the database's Well-Known Binary (WKB) format into GeoJSON at the application layer (Python/Pydantic) or at the database layer (PostgreSQL).

## Decision

1. **Database-Level Serialization:** We will utilize PostGIS's native `ST_AsGeoJSON` function at the repository layer to convert all geometries before they leave the database.
2. **Schema Type Handling:** Pydantic output schemas (`*Out`) will use the `pydantic.Json` type to transparently parse the double-escaped string returned by PostgreSQL into a properly nested JSON dictionary for the API response.
3. **Payload Ignorance:** Pydantic input schemas (`*Create`, `*Update`) will accept standard Python dictionaries (`Dict[str, Any]`), keeping the API contract completely decoupled from `GeoAlchemy2` internals.

## Consequences

- **Positive:** Significant performance gains by leveraging PostgreSQL's C-level extensions for spatial calculations rather than incurring Python processing overhead.
- **Positive:** Strict separation of concerns; Pydantic remains a pure validation layer without needing spatial parsing libraries.
- **Negative:** Repository queries will require explicit mapping using `ST_AsGeoJSON`, which is slightly more verbose than relying on standard SQLAlchemy object fetching.
