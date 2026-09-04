# ADR-001: Monorepo

**Status:** Superseded by ADR-010

## Context

The system spans several deployable units with different runtimes: an
edge agent (Python, runs on RPi hardware at each building), a backend API
(Python, cloud), an ML pipeline (Python, GPU-backed), and an admin/shop
dashboard (Next.js). They share types and a map schema, and change
together frequently during early development.

## Decision

Single GitHub repository (`indoornav`), with each deployable unit under
`apps/`, shared code under `packages/`, and infra config under `infra/`.
Each app deploys independently (separate CI jobs, separate deploy
targets) despite living in one repo.

## Consequences

- Cross-cutting changes (e.g. a shared type change) land in one PR instead
  of being coordinated across repos.
- CI must scope its jobs per-app (already reflected in
  `.github/workflows/ci.yml`) rather than running everything on every push.
- As the shop-owner dashboard and mobile app are added, they extend this
  same structure rather than getting their own repos.
