from typing import Any, Dict, List
from fastapi import APIRouter, Depends, status

from src.core.security import get_current_token_payload, RoleChecker
from src.core.dependencies import get_buildings_service

from src.buildings.schemas import (
    BuildingCreate, BuildingOut, 
    BuildingAccessOut, BuildingStaffOut, BuildingStaffAdd,
    AccessPointCreate, AccessPointOut, BuildingBoundaryUpdate
)
from src.buildings.service import BuildingsService

router = APIRouter(prefix="/buildings", tags=["Buildings"])

@router.post("", response_model=BuildingOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(RoleChecker(["super_admin"]))])
async def create_building(
    building_in: BuildingCreate,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BuildingsService = Depends(get_buildings_service)
):
    """
    Provision a new building footprint. 
    Restricted to platform super_admins (White-glove provisioning).
    """
    return await service.create_building(building_in, current_user_role=token_payload["role"])

@router.get("", response_model=List[BuildingOut])
async def list_buildings(
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BuildingsService = Depends(get_buildings_service)
):
    """
    Returns all public buildings, PLUS any private buildings the current user has staff access to.
    Super admins see everything.
    """
    return await service.list_visible_buildings(
        current_user_id=int(token_payload["user_id"]), 
        current_user_role=token_payload["role"]
    )

@router.get("/{building_id}", response_model=BuildingOut)
async def get_building(
    building_id: int,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BuildingsService = Depends(get_buildings_service)
):
    """Retrieve a specific building. Ocults private buildings from unauthorized users."""
    return await service.get_building(
        building_id=building_id,
        current_user_id=int(token_payload["user_id"]), 
        current_user_role=token_payload["role"]
    )

@router.post("/{building_id}/staff", response_model=BuildingAccessOut, status_code=status.HTTP_201_CREATED)
async def add_building_staff(
    building_id: int,
    staff_in: BuildingStaffAdd,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BuildingsService = Depends(get_buildings_service)
):
    """
    Assign a user to a building via exact email match. 
    Requires current user to be an 'admin' of the target building.
    """
    return await service.add_staff(
        building_id=building_id,
        email=staff_in.email,
        role=staff_in.role,
        current_user_id=int(token_payload["user_id"]),
        current_user_role=token_payload["role"]
    )

@router.get("/{building_id}/staff", response_model=List[BuildingStaffOut])
async def list_building_staff(
    building_id: int,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BuildingsService = Depends(get_buildings_service)
):
    """View all staff assigned to a building. Requires admin privileges."""
    return await service.list_staff(
        building_id=building_id,
        current_user_id=int(token_payload["user_id"]),
        current_user_role=token_payload["role"]
    )

@router.post("/{building_id}/access-points", response_model=AccessPointOut, status_code=status.HTTP_201_CREATED)
async def create_access_point(
    building_id: int,
    ap_in: AccessPointCreate,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BuildingsService = Depends(get_buildings_service)
):
    """Add a map anchor (entrance/exit). Requires admin or editor privileges."""
    return await service.create_access_point(
        building_id=building_id,
        obj_in=ap_in,
        current_user_id=int(token_payload["user_id"]),
        current_user_role=token_payload["role"]
    )

@router.get("/{building_id}/access-points", response_model=List[AccessPointOut])
async def list_access_points(
    building_id: int,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BuildingsService = Depends(get_buildings_service)
):
    """View all map anchors for a building. Follows building visibility rules."""
    return await service.list_access_points(
        building_id=building_id,
        current_user_id=int(token_payload["user_id"]),
        current_user_role=token_payload["role"]
    )

@router.patch("/{building_id}/boundary", response_model=BuildingOut, dependencies=[Depends(RoleChecker(["super_admin"]))])
async def update_building_boundary(
    building_id: int,
    boundary_in: BuildingBoundaryUpdate,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BuildingsService = Depends(get_buildings_service)
):
    """
    Update the spatial footprint (geofence) of a facility.
    Restricted to platform super_admins to protect PostGIS integrity.
    """
    return await service.update_building_boundary(
        building_id=building_id,
        boundary_geom=boundary_in.boundary_geom,
        current_user_id=int(token_payload["user_id"]),
        current_user_role=token_payload["role"]
    )