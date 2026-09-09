# ADR 018: Stateless JWT Authentication & RBAC

**Date:** 2026-09-09
**Status:** Accepted

## Context

The IndoorNav platform must authenticate multiple types of clients: web dashboards (for admins and shop owners), mobile apps (for navigation users), and edge agents (Raspberry Pis capturing CCTV/WiFi data). Using traditional server-side session cookies is difficult to scale and does not work well natively with IoT edge devices or cross-domain mobile applications.

## Decision

We will implement stateless JSON Web Tokens (JWT) for authentication and authorization.

1. **Cryptography:** Passwords will be hashed using `bcrypt` via the `passlib` library.
2. **Stateless Tokens:** Upon login, the server will issue a JWT containing the user's ID (`sub`) and role (`role`). The server will not store this token in the database.
3. **Role-Based Access Control (RBAC):** We will use a custom FastAPI dependency (`RoleChecker`) to intercept requests, decode the JWT, and verify that the user's role exists in the endpoint's allowed roles list before granting access.

## Consequences

- **Positive:** Infinite horizontal scaling. The backend does not need to query a Redis session store for every API request, significantly reducing latency. Seamless compatibility with mobile and edge agent clients.
- **Negative:** Because tokens are stateless, they cannot be easily revoked before they expire. If an admin bans a user, that user's existing token remains valid until its expiration time is reached unless we implement a complex token blocklist later.
