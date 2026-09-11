# ADR 023: Zero-Knowledge Visibility for Private Resources

## Status

Accepted

## Context

The mapping platform supports both public spaces and private, restricted environments (e.g., corporate campuses, unreleased venues). When a user requests a specific building via `GET /buildings/{id}`, we must evaluate their authorization. If the API returns a `403 PermissionDenied` for private buildings but a `404 ResourceNotFound` for non-existent ones, an attacker can iterate through integer IDs to map out the existence and volume of private infrastructure on the platform (an Information Disclosure vulnerability).

## Decision

1. **Zero-Knowledge Responses:** When an authenticated user attempts to access a private building (or its sub-resources like access points) that they do not have explicit staff access to, the service layer will raise a `ResourceNotFound (404)` exception instead of `PermissionDenied (403)`.
2. **Unified Visibility Checking:** Sub-resource endpoints (like `GET /buildings/{id}/access-points`) must call the parent `get_building` method first to ensure the zero-knowledge visibility check cascades down to all related data.
3. **Super Admin Bypass:** The `super_admin` role bypasses this check and can see the true state (existence) of all resources.

## Consequences

- **Positive:** Completely prevents resource enumeration attacks. Attackers cannot distinguish between a building that does not exist and a building they are not allowed to see.
- **Positive:** Secures private tenant privacy before they officially launch their maps to the public.
- **Negative:** Slightly complicates debugging for legitimate users or frontend developers, as a misconfigured access token will result in a "Not Found" error rather than a clear permissions warning.
