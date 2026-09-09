# ADR 017: Framework-Agnostic Exception Handling

**Date:** 2026-09-09
**Status:** Accepted

## Context

In typical FastAPI applications, errors are returned to the client by raising `fastapi.HTTPException` deep within the business logic. However, under Domain-Driven Design (DDD), the Service layer should be completely agnostic to the delivery mechanism (HTTP). If a service knows about HTTP status codes, it becomes tightly coupled to the web framework, making it difficult to reuse that exact same service logic in a background Celery worker, a CLI script, or an edge agent.

## Decision

We will centralize error handling using pure Python exceptions.

1. **`AppException` Base Class:** All domain errors must inherit from a custom `AppException` defined in `src/core/exceptions.py`.
2. **Pure Services:** Domain services will raise standard Python exceptions (e.g., `ResourceNotFound`, `PermissionDenied`) instead of FastAPI HTTPExceptions.
3. **Global Interception:** The FastAPI application instance will register a global exception handler (`setup_exception_handlers`) at startup. This handler catches any `AppException` bubbling up from the services and automatically serializes it into a standardized HTTP JSON response.

## Consequences

- **Positive:** Business logic (Services) remains completely decoupled from FastAPI. Error payload structures are strictly standardized across the entire API, making frontend integration highly predictable.
- **Negative:** Developers must remember to subclass `AppException` rather than reaching for the familiar `HTTPException` when writing new domain features.
