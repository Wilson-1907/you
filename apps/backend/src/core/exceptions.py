from typing import Any, Dict, Optional
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

class AppException(Exception):
    """
    Base exception class for all domain-level errors.
    Services raise this (or its subclasses) so they remain framework-agnostic.
    """
    def __init__(
        self, 
        status_code: int, 
        message: str, 
        details: Optional[Dict[str, Any]] = None
    ):
        self.status_code = status_code
        self.message = message
        self.details = details or {}

class ResourceNotFound(AppException):
    def __init__(self, message: str = "The requested resource was not found.", details: Optional[Dict[str, Any]] = None):
        super().__init__(status_code=404, message=message, details=details)

class PermissionDenied(AppException):
    def __init__(self, message: str = "You do not have permission to perform this action.", details: Optional[Dict[str, Any]] = None):
        super().__init__(status_code=403, message=message, details=details)

class Unauthorized(AppException):
    def __init__(self, message: str = "Authentication credentials were not provided or are invalid.", details: Optional[Dict[str, Any]] = None):
        super().__init__(status_code=401, message=message, details=details)

class BadRequest(AppException):
    def __init__(self, message: str = "The request could not be processed due to invalid client input.", details: Optional[Dict[str, Any]] = None):
        super().__init__(status_code=400, message=message, details=details)

def setup_exception_handlers(app: FastAPI) -> None:
    """
    Registers the global exception handler for the FastAPI application.
    Intercepts any AppException raised anywhere in the domain services
    and formats it into a standardized JSON response for the frontend.
    """
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": True,
                "message": exc.message,
                "details": exc.details,
                "path": request.url.path,
            }
        )