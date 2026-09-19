from typing import Literal
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import PermissionDenied, ResourceNotFound, BadRequest
from src.buildings.schemas import (
    BuildingCreate, 
    BuildingAccessCreate, 
    AccessPointCreate, 
    BuildingBoundaryUpdate
)
from src.buildings.repository import BuildingRepository, BuildingAccessRepository, AccessPointRepository
from src.identity.repository import IdentityRepository

class BuildingsService:
    def __init__(
        self,
        session: AsyncSession,
        building_repo: BuildingRepository,
        access_repo: BuildingAccessRepository,
        ap_repo: AccessPointRepository,
        identity_repo: IdentityRepository
    ):
        self.session = session
        self.building_repo = building_repo
        self.access_repo = access_repo
        self.ap_repo = ap_repo
        self.identity_repo = identity_repo

    async def get_total_buildings_count(self) -> int:
        """Internal metric aggregation method. Orchestrated by Dashboard domain."""
        return await self.building_repo.count_all(self.session)

    async def _check_permission(self, building_id: int, user_id: int, user_role: str, allowed_roles: list[str]) -> None:
        """
        Gatekeeper for domain-level modification access.
        Assumes visibility (ADR-023) has ALREADY been verified by get_building().
        """
        if user_role == "super_admin":
            return
            
        domain_role = await self.access_repo.get_user_role(self.session, building_id, user_id)
        if not domain_role:
            raise PermissionDenied(message="You do not have permission to modify this building.")
            
        if domain_role not in allowed_roles:
            raise PermissionDenied(message=f"Requires one of {allowed_roles} roles. Your role: {domain_role}.")

    async def create_building(self, obj_in: BuildingCreate, current_user_role: str):
        """White-glove provisioning: Only platform admins can draw boundaries."""
        if current_user_role != "super_admin":
            raise PermissionDenied(message="Only platform administrators can provision new buildings.")
            
        return await self.building_repo.create(self.session, obj_in)

    async def list_visible_buildings(self, current_user_id: int, current_user_role: str):
        is_super = current_user_role == "super_admin"
        return await self.building_repo.get_visible(self.session, current_user_id, is_super)

    async def get_building(self, building_id: int, current_user_id: int, current_user_role: str):
        """
        Fetches building using optimized DB-level visibility check.
        Returns 404 if building doesn't exist OR if it's private and user lacks access.
        """
        is_super = current_user_role == "super_admin"
        building = await self.building_repo.get_visible_by_id(
            self.session, building_id, current_user_id, is_super
        )
        
        if not building:
            raise ResourceNotFound(message="Building not found.")
            
        return building

    async def add_staff(
        self, 
        building_id: int, 
        email: str, 
        role: Literal["admin", "editor", "viewer"], 
        current_user_id: int, 
        current_user_role: str
    ):
        # 1. Enforce ADR-023 Zero-Knowledge Visibility first
        await self.get_building(building_id, current_user_id, current_user_role)
        # 2. Enforce modification permissions
        await self._check_permission(building_id, current_user_id, current_user_role, ["admin"])

        user_to_add = await self.identity_repo.get_user_by_email(email)
        if not user_to_add:
            raise ResourceNotFound(message="User not found. Please ask them to register a free account first.")

        existing_role = await self.access_repo.get_user_role(self.session, building_id, user_to_add.id)
        if existing_role:
            raise BadRequest(message=f"User is already assigned to this building as '{existing_role}'.")

        access_in = BuildingAccessCreate(user_id=user_to_add.id, role=role)
        return await self.access_repo.grant_access(self.session, building_id, access_in)

    async def list_staff(self, building_id: int, current_user_id: int, current_user_role: str):
        # Enforce ADR-023 Zero-Knowledge Visibility first
        await self.get_building(building_id, current_user_id, current_user_role)
        await self._check_permission(building_id, current_user_id, current_user_role, ["admin"])
        
        return await self.access_repo.get_building_staff(self.session, building_id)

    async def create_access_point(
        self, 
        building_id: int, 
        obj_in: AccessPointCreate, 
        current_user_id: int, 
        current_user_role: str
    ):
        # Enforce ADR-023 Zero-Knowledge Visibility first
        await self.get_building(building_id, current_user_id, current_user_role)
        await self._check_permission(building_id, current_user_id, current_user_role, ["admin", "editor"])
        
        # Prevent Multi-Tenant Data Bleed (IDOR)
        is_valid_node = await self.ap_repo.verify_node_belongs_to_building(
            self.session, obj_in.node_id, building_id
        )
        if not is_valid_node:
            raise BadRequest(message="Security violation: The specified Node does not exist or belongs to a different building.")

        return await self.ap_repo.create(self.session, building_id, obj_in)

    async def list_access_points(self, building_id: int, current_user_id: int, current_user_role: str):
        # Enforce ADR-023 Zero-Knowledge Visibility first
        await self.get_building(building_id, current_user_id, current_user_role)
        return await self.ap_repo.get_by_building(self.session, building_id)

    async def update_building_boundary(
        self, 
        building_id: int, 
        boundary_geom: dict, 
        current_user_id: int, 
        current_user_role: str
    ):
        # 1. Enforce ADR-023 Zero-Knowledge Visibility first
        await self.get_building(building_id, current_user_id, current_user_role)
        
        # 2. Strict Super Admin Check (No building-level admins allowed)
        if current_user_role != "super_admin":
            raise PermissionDenied(message="Only platform administrators can modify spatial boundaries.")
        
        # 3. Construct boundary-specific update payload
        update_obj = BuildingBoundaryUpdate(boundary_geom=boundary_geom)
        
        # 4. Execute dedicated PostGIS update
        return await self.building_repo.update_boundary(self.session, building_id, update_obj)