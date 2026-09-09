# ADR 016: Database Connection Pooling Strategy

**Date:** 2026-09-09
**Status:** Accepted

## Context

FastAPI's asynchronous nature allows it to handle thousands of concurrent HTTP requests. However, PostgreSQL assigns a dedicated OS process and memory block to every active connection. Opening a new database connection per HTTP request would quickly exhaust PostgreSQL's process limits (`max_connections`), leading to `FATAL: sorry, too many clients already` errors, especially when executing resource-heavy PostGIS routing algorithms.

## Decision

We are utilizing SQLAlchemy's built-in connection pooler via `create_async_engine` instead of creating new connections on the fly or deploying an external pooler (like PgBouncer) at this stage.

The initial configuration is tuned for a balanced, mid-tier database host:

- **`pool_size=20`**: Maintains 20 persistent connections in the background.
- **`max_overflow=10`**: Permits up to 10 additional temporary connections during traffic spikes (maximum concurrent DB operations = 30).
- **`pool_timeout=30`**: HTTP requests waiting for a free connection will abort and return an error after 30 seconds.
- **`pool_pre_ping=True`**: Executes a lightweight `SELECT 1` before checking out a connection to ensure the connection hasn't been unexpectedly dropped by the OS or network.

## Consequences

- **Positive:** Dramatically reduces request latency by eliminating TCP handshake and authentication overhead per request. Protects the PostgreSQL instance from out-of-memory crashes during traffic spikes.
- **Negative:** The application is hard-capped at 30 concurrent database operations. If traffic routinely exceeds this limit, we will need to vertically scale the database instance (RAM/CPU) and increase these numbers, or introduce an external multiplexer like PgBouncer.
