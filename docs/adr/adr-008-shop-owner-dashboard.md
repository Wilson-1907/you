# ADR-008: Shop-owner dashboard as part of the admin React app

## Context

Shop owners (mall tenants) need a way to post daily deals and see the store record the admin has assigned them (store number + resident name, e.g. "Store 12 = KFC"). This is a distinct user role from the building admin, but the underlying data (store/room records) is the same data the admin panel already manages.

## Decision

Build the shop-owner dashboard as a separate, role-gated section of the admin React app (located in the `indoornav-frontend` repository) rather than a new application. Onboarding is **admin-invited**: the admin links a shop-owner account to a store record (at labelling time or after) — there is no open self-serve signup or claim flow. This avoids someone claiming a store they don't occupy and keeps auth simpler (one app, one auth system, role-based access control distinguishing admin vs. shop-owner views).

## Consequences

- No new deployment target, no new mobile app to build/ship for this piece — the existing admin dashboard work already scoped for Phase 1 extends naturally in Phase 2 within the `indoornav-frontend` repo.
- Needs role-based access control added to the React app (shop owners see only their own store's deals, not the full admin map-editing surface), which isn't in the current dashboard issues — a real addition of scope, just a smaller one than a separate app would have been.
- The admin's store-labelling flow (Phase 1) needs an "invite shop owner" action added downstream in Phase 2, tying a store record to a shop-owner account/email.
