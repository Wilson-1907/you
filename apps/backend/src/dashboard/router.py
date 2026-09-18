from typing import Any, Dict
from fastapi import APIRouter, Depends

from src.core.security import get_current_token_payload, RoleChecker
from src.core.dependencies import get_buildings_service, get_identity_service, get_maps_service

from src.dashboard.schemas import DashboardMetricsResponse, NodeMetrics
from src.buildings.service import BuildingsService
from src.identity.service import IdentityService
from src.maps.service import MapsService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get(
    "/metrics", 
    response_model=DashboardMetricsResponse,
    dependencies=[Depends(RoleChecker(["super_admin"]))]
)
async def get_dashboard_metrics(
    buildings_service: BuildingsService = Depends(get_buildings_service),
    identity_service: IdentityService = Depends(get_identity_service),
    maps_service: MapsService = Depends(get_maps_service)
):
    """
    Aggregates top-level metrics across multiple domains.
    Restricted to super_admin.
    """
    # Await queries sequentially to prevent SQLAlchemy concurrent connection crashes
    total_facilities = await buildings_service.get_total_buildings_count()
    total_users = await identity_service.get_total_users_count()
    node_metrics = await maps_service.get_total_node_metrics()

    return DashboardMetricsResponse(
        total_facilities=total_facilities,
        total_users=total_users,
        nodes=NodeMetrics(**node_metrics)
    )