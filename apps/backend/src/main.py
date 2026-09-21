import os
from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.core.config import settings
from src.core.exceptions import setup_exception_handlers

from src.identity.router import router as identity_router
from src.buildings.router import router as buildings_router
from src.business.router import router as business_router
from src.maps.router import router as maps_router
from src.dashboard.router import router as dashboard_router
from src.super_admin.router import router as super_admin_router

# 1. App Initialization
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="IndoorNav Core API for Maps, Routing, and Multi-Tenant Management",
    version="1.0.0",
    docs_url=f"{settings.API_V1_STR}/docs",
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# [NEW] Mount the Static Directory for serving floor plan images
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# 2. CORS Middleware Configuration
# Temporarily allowing all origins ("*") for smooth local frontend development.
# We will restrict this to specific domains using the .env file before production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Exception Handler Registration
# Activates the DDD exception architecture we documented in ADR-017
setup_exception_handlers(app)

# 4. Health Check Endpoint
# Placed at the root (not versioned) because DevOps tools, load balancers, 
# and edge agents just need to know if the server itself is alive.
@app.get("/health", tags=["Infrastructure"])
async def health_check():
    return {
        "status": "healthy", 
        "project": settings.PROJECT_NAME,
        "environment": settings.ENVIRONMENT
    }

# 5. API Router Mounting (The Namespace)
# This is the master router for v1. All future domains (Identity, Maps, Buildings) 
# will be plugged into this router.
api_router = APIRouter(prefix=settings.API_V1_STR)

app.include_router(api_router)
api_router.include_router(identity_router)
api_router.include_router(buildings_router)
api_router.include_router(business_router)
api_router.include_router(maps_router)
api_router.include_router(dashboard_router)
api_router.include_router(super_admin_router)