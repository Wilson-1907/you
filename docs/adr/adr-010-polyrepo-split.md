# ADR-010: Polyrepo Split for Frontend and Backend

## Context

Originally, the project was structured as a monorepo (see ADR-001) to share TypeScript types between the FastAPI backend and the Next.js admin dashboard. Mixing a heavy Python spatial/ML environment with a Node/React ecosystem created friction, and the frontend code was distracting from the core backend engine.

## Decision

Abandon the monorepo structure in favor of a Polyrepo architecture.

- `indoornav-core` (this repository) will house only the backend systems: the FastAPI app, the ML pipeline, and the RPi edge-agent.
- `indoornav-frontend` has been created as a completely separate Git repository for the UI.
- The `packages/shared/` directory is deleted.

## Consequences

- CI/CD pipelines are vastly simpler.
- We lose the ability to share physical TypeScript type definitions across the stack.
- The API contract will now be strictly enforced via FastAPI's auto-generated OpenAPI (Swagger) documentation.
