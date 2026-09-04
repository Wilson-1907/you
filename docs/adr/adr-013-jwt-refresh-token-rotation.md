# ADR-013: JWT Refresh Token Rotation and Cascading Revocation

**Status:** Accepted

## Context

For the Identity module, we need a secure, stateless authentication mechanism. Standard JWT (JSON Web Token) access tokens are stateless and scale well, but if stolen, they can be used maliciously until they expire. To mitigate this, access tokens are kept short-lived (e.g., 15 minutes), and long-lived refresh tokens are used to request new ones.

However, if a refresh token is stolen, a malicious actor could theoretically maintain access indefinitely. We need a way to detect theft and contain the blast radius without relying on an expensive external identity provider like Auth0.

## Decision

We will implement **Refresh Token Rotation with Cascading Revocation**.

1. Every time a client requests a new access token, they must exchange their current refresh token.
2. The backend generates a _new_ access token and a _new_ refresh token, invalidating the old refresh token.
3. Every refresh token in a continuous chain shares a UUID `family_id`.
4. **The Trap:** If a hacker steals a refresh token and tries to use it _after_ the legitimate user has already rotated it, the backend will recognize the reuse. It will immediately trigger cascading revocation, burning the entire `family_id` and forcing the legitimate user to log in again.

## Consequences

- **Pros:** Enterprise-grade security that strictly contains the blast radius of compromised tokens. Keeps auth in-house and cost-free.
- **Cons:** Refreshing a token requires a database write (to invalidate the old token and store the new one), slightly increasing database load during rotation events.
- **Frontend Impact:** The React dashboard must be programmed to handle 401 Unauthorized responses gracefully by silently attempting a refresh. If the refresh also fails (due to family revocation), it must immediately dump local state and kick the user back to the login screen.
