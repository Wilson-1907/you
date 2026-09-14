# ADR-014: Enforce Cryptographic Uniqueness in JWT Access Tokens

**Status:** Accepted

## Context

The Identity module issues stateless JWT access tokens containing `sub`, `role`, and `exp` (expiration) claims. Because the `exp` claim resolves to the nearest second, multiple tokens issued to the same user within the same one-second window produced identical payload hashes.

This lack of cryptographic uniqueness caused test suite collisions (refresh tokens returning the exact same access token string) and introduced a security blindspot where identical tokens could not be individually tracked, audited, or theoretically blacklisted.

## Decision

We will adhere strictly to RFC 7519 by injecting a universally unique identifier (`jti` claim) and an issued-at timestamp (`iat` claim) into every generated access token payload.

## Consequences

- **Pros:** Guarantees 100% cryptographic uniqueness for every token issued, regardless of generation speed. Naturally resolves race conditions in automated testing. Establishes the necessary data structure if we ever need to implement a stateless token blocklist (e.g., storing revoked `jti`s in Redis).
- **Cons:** Marginally increases the byte size of the JWT payload, which has a negligible impact on network transit overhead.
