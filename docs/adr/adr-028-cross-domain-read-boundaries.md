# 28. Cross-Domain Read Boundaries for Super Admin

Date: 2026-09-18
Status: Accepted

## Context

The platform requires a "God-Mode" overview for super administrators, which necessitates aggregating data across multiple isolated domains (e.g., `buildings`, `shops`, `spatial`). As we implement the Facilities Management dashboard within the `super_admin` domain, we must determine how this module interacts with the core entities it manages without violating Domain-Driven Design (DDD) principles. Duplicating creation, update, or deletion logic inside the `super_admin` module would lead to scattered business rules and validation logic.

## Decision

We are enforcing a strict read-only boundary for the `super_admin` domain regarding external entities:

1. **Read-Only Aggregation Layer:** Endpoints within the `super_admin` domain (e.g., `/api/v1/super-admin/facilities`) are strictly `GET` operations. This domain is permitted to perform complex, cross-domain SQL joins and correlated scalar subqueries to aggregate high-level metrics (e.g., total nodes, degraded nodes, active commercial units) for diagnostic dashboards.
2. **Strict Mutation Isolation:** The `super_admin` domain is prohibited from containing write operations (POST, PUT, DELETE) for external entities. Any action that mutates a core entity (such as registering a new facility) must be handled exclusively by the domain that owns it (e.g., the `building` domain's POST endpoint).

## Consequences

- **Positive:** Core business logic and validation rules remain strictly encapsulated within their respective owning domains. The `super_admin` domain remains a thin, highly optimized analytical and directory layer.
- **Negative:** The frontend architecture must orchestrate cross-domain API calls. For example, clicking "Register Facility" in the Super Admin dashboard will trigger a POST request to the `/api/v1/buildings` route rather than a route under `/super-admin`.
