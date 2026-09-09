# ADR 019: API Versioning and Namespace Strategy

**Date:** 2026-09-09
**Status:** Accepted

## Context

The IndoorNav Core backend will serve multiple diverse clients, including web dashboards, mobile applications, and remote edge agents (Raspberry Pis). Over time, the API contracts (JSON schemas) will inevitably change. If we overwrite existing endpoints with breaking changes, deployed IoT edge agents and older mobile app installations will fail. Additionally, because clients are hosted on different domains/ports, Cross-Origin Resource Sharing (CORS) must be configured centrally.

## Decision

1. **URL-Based Versioning:** We will strictly enforce URL-based versioning for all domain endpoints (e.g., `/api/v1/buildings`).
2. **Master Router:** `src/main.py` will not mount domain routes directly. Instead, it will mount a versioned master router (e.g., `api_v1_router`). All domain-specific routers will plug into this master router.
3. **Deprecation Lifecycle:** When breaking changes are required, a new `v2` router and associated Pydantic schemas will be created alongside `v1`. The `v1` endpoints will be preserved until client telemetry confirms they are no longer actively used.
4. **CORS Management:** CORS middleware will be applied globally at the `FastAPI` app level. In development, origins will be relaxed to allow local frontend testing. In production, origins will be strictly bound to the specific domains defined in the environment configuration.

## Consequences

- **Positive:** Guarantees backward compatibility for physical IoT devices and mobile apps that are slow to update. Provides a clean namespace separation.
- **Negative:** During a migration phase (e.g., v1 to v2), developers must maintain dual routers and schemas, slightly increasing code footprint and maintenance overhead until the old version is sunset.
