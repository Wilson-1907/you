# ADR 022: White-Glove Tenant Provisioning and Exact-Match User Discovery

## Status

Accepted

## Context

The platform operates as a multi-tenant B2B2C system. We need a secure mechanism to provision new building environments (tenants) and assign administrative rights. Because the database contains both business staff and normal end-users, we must prevent email enumeration and directory scraping. A standard "search for a user to add" feature would expose the global user base to any building admin.

## Decision

1. **White-Glove Provisioning:** The creation of new `Building` entities and their spatial boundaries is strictly restricted to global `super_admin` accounts. Tenants cannot self-onboard.
2. **Exact-Match User Discovery:** When a `super_admin` assigns a building admin, or when a building admin invites staff, they must provide the exact registered email address of the target user.
3. **Cross-Domain Orchestration:** The `buildings` service performs this lookup by injecting the `IdentityRepository` to query the `users` table directly.
4. **Zero-Knowledge Failures:** If the exact email does not exist, the API returns a generic `404 ResourceNotFound`. It does not offer suggestions or partial matches. The target user must proactively create a free account before they can be assigned a role.

## Consequences

- **Positive:** Complete protection of user privacy; zero risk of email enumeration or directory scraping by malicious tenant admins.
- **Positive:** Clean separation of concerns; the `buildings` module leverages the `identity` module for user lookups without duplicating data.
- **Negative:** Slightly higher onboarding friction. Staff members cannot be sent a native platform invitation link via the `buildings` module; they must be instructed externally to register an account first before they can be added to a building's staff roster.
