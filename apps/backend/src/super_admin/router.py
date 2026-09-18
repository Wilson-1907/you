from fastapi import APIRouter, Depends

from src.core.security import RoleChecker
from src.core.dependencies import get_super_admin_service
from src.super_admin.schemas import FacilityAdminResponse
from src.super_admin.service import SuperAdminService

router = APIRouter(prefix="/super-admin", tags=["Super Admin"])

@router.get(
    "/facilities",
    response_model=list[FacilityAdminResponse],
    dependencies=[Depends(RoleChecker(["super_admin"]))]
)
async def get_facilities_overview(
    super_admin_service: SuperAdminService = Depends(get_super_admin_service)
):
    """
    Retrieves a God-Mode overview of all facilities, aggregating 
    cross-domain metrics like shop counts, floor counts, and hardware telemetry.
    Strictly restricted to super_admin users.
    """
    return await super_admin_service.get_facilities_overview()