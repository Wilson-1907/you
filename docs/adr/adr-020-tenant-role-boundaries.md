# ADR 020: Platform Registration and Granular Domain Access Control

## Status

Accepted

## Context

The platform implements a multi-layered, highly granular access control model. Rather than relying on a single, global role column, authorization is split between platform-level identity and domain-specific tenant access. According to the schema constraints:

- **Platform Identity (`users` table):** Strictly constrained to `super_admin` or `normal_user`.
- **Building Domain (`building_access` table):** Junction table handling permissions for private or managed buildings with roles: `admin`, `editor`, `viewer`.
- **Shop Domain (`shop_access` table):** Junction table handling vendor permissions with roles: `owner`, `manager`, `staff`.

We must ensure that public-facing authentication endpoints cannot be exploited to escalate platform privileges or bypass junction table assignments.

## Decision

1. **Strict Platform Defaults:** The public `POST /auth/register` endpoint will exclusively create accounts with the `normal_user` role in the `users` table.
2. **Schema Isolation:** The Pydantic `UserCreate` schema used for public registration must explicitly omit the `role` field.
3. **Domain Junction Segregation:** Access to manage buildings or shops cannot be granted during standard user registration. Assignments to `building_access` and `shop_access` must be explicitly provisioned by authorized actors (e.g., a `super_admin` or an existing building `admin`) via completely separate, protected internal endpoints.

## Consequences

- **Positive:** Complete separation of concerns. A user can easily be a visitor (`normal_user`) platform-wide, an `admin` for a specific private building, and `staff` at a specific shop without conflicting global roles. Zero risk of privilege escalation via the public onboarding flow.
- **Negative/Friction:** We cannot rely solely on the JWT `role` claim to authorize building or shop modifications. Route dependencies will need to query the `building_access` or `shop_access` tables to verify domain-specific permissions.
