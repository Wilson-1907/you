# ADR-027: Centralized Dependency Injection Registry

**Date:** 2026-09-17
**Status:** Accepted

## Context

As our modular monolith expanded to include interconnected domains (`identity`, `buildings`, `business`, `maps`, and `dashboard`), domain services increasingly required cross-domain dependencies. Initially, FastAPI dependency builder functions (e.g., `get_business_service`) were defined locally within their respective router files (`src/<domain>/router.py`).

This local definition pattern caused several architectural friction points:

1. **Circular Imports:** Aggregate domains (like `dashboard`) or highly coupled domains (like `business` requiring `buildings` validation) were forced to import dependency builders from sibling routers, tangling the module graph.
2. **DRY Violations:** Builder functions were duplicated or redefined to avoid import loops.
3. **Router Clutter:** Route files became bloated with low-level repository and database imports necessary only for instantiating the services.

## Decision

We will extract all FastAPI dependency builder functions into a centralized registry located at `src/core/dependencies.py`.

- All domain routers will import their required services exclusively from this core registry.
- The centralized file will handle all repository instantiation, database session injection (`get_db`), and nested service injection (e.g., injecting `BuildingsService` into `MapsService`).

## Consequences

- **Positive:** Completely eliminates the risk of circular imports between domain routers.
- **Positive:** Dramatically simplifies the router files, leaving them purely focused on request parsing, route handling, and response serialization.
- **Positive:** Establishes a single, highly visible location for wiring up complex service dependencies, making it easier to mock these dependencies during testing (`app.dependency_overrides`).
- **Negative:** The `src/core/dependencies.py` file will grow linearly with the number of domains, which is an acceptable trade-off for maintaining strict domain isolation in the route handlers.
