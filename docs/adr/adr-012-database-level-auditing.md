# ADR-012: Database-Level Auditing via PostgreSQL Triggers

**Status:** Accepted

## Context

We need reliable `updated_at` timestamps across our core tables (`users`, `shops`, `promotions`, etc.) for auditing, cache invalidation, and data synchronization. The standard Python approach is to use SQLAlchemy's `onupdate=func.now()` parameter. However, this approach only works when updates are executed directly through the FastAPI backend via the ORM. If a developer, DBA, or background script manually updates a record using raw SQL, the timestamp will not update, silently breaking audit trails and sync logic.

## Decision

We will enforce `updated_at` timestamps at the database hardware level using PostgreSQL `BEFORE UPDATE` triggers, rather than relying on SQLAlchemy.

A single generic PL/pgSQL function (`set_updated_at()`) will be created, and a trigger will be attached to every table requiring an `updated_at` column. SQLAlchemy models will define the column with `server_default=func.now()` but will explicitly omit the `onupdate` parameter.

## Consequences

- **Pros:** 100% guaranteed data integrity. Audit trails remain accurate regardless of who or what mutates the data.
- **Cons:** Triggers cannot be generated automatically by SQLAlchemy's `Base.metadata`. Developers must manually inject raw SQL strings into the generated Alembic migration files to create the function and attach the triggers to new tables.
- **Developer Experience:** Any future table added to the schema with an `updated_at` column must have its trigger explicitly added in the migration script.
