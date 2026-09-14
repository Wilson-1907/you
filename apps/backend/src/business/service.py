from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError

from src.core.exceptions import ResourceNotFound, PermissionDenied, BadRequest
from src.business.schemas import (
    ShopCreate, ShopHourCreate, 
    ShopHoursExceptionCreate, PromotionCreate, ShopStaffAdd
)
from src.business.repository import (
    ShopRepository, ShopHoursRepository, 
    PromotionRepository, ShopAccessRepository
)
from src.buildings.service import BuildingsService
from src.maps.repository import NodeRepository, FloorRepository
from src.identity.repository import IdentityRepository


class BusinessService:
    def __init__(
        self,
        session: AsyncSession,
        shop_repo: ShopRepository,
        hours_repo: ShopHoursRepository,
        promo_repo: PromotionRepository,
        access_repo: ShopAccessRepository,
        buildings_service: BuildingsService,
        node_repo: NodeRepository,
        floor_repo: FloorRepository,
        identity_repo: IdentityRepository
    ):
        self.session = session
        self.shop_repo = shop_repo
        self.hours_repo = hours_repo
        self.promo_repo = promo_repo
        self.access_repo = access_repo
        self.buildings_service = buildings_service
        self.node_repo = node_repo
        self.floor_repo = floor_repo
        self.identity_repo = identity_repo

    # ==========================================
    # Two-Tier Authorization Gatekeepers
    # ==========================================

    async def get_shop_with_visibility(self, shop_id: int, user_id: int, user_role: str):
        """
        Tier 1 (Read): Ensures the user can see the shop by checking the parent building's Zero-Knowledge visibility.
        """
        shop = await self.shop_repo.get_by_id(self.session, shop_id)
        if not shop:
            raise ResourceNotFound(message="Shop not found.")
            
        # Cascades to the Buildings module. Will raise 404 if the building is private to this user.
        await self.buildings_service.get_building(shop.building_id, user_id, user_role)
        return shop

    async def _verify_shop_mutation_access(
        self, shop_id: int, user_id: int, user_role: str, allowed_shop_roles: list[str] = ["owner", "manager"]
    ):
        """
        Tier 2 (Write): To modify a shop, a user must either be a Building Admin/Editor 
        OR have a valid role in the ShopAccess table.
        """
        shop = await self.get_shop_with_visibility(shop_id, user_id, user_role)
        
        # Super-admins bypass by default (handled in buildings_service), but let's check building-level rights first
        try:
            await self.buildings_service._check_permission(
                shop.building_id, user_id, user_role, allowed_roles=["admin", "editor"]
            )
            return shop  # Building admins can do anything to the shop
        except PermissionDenied:
            pass # Fall back to checking Shop-level RBAC
            
        shop_user_role = await self.access_repo.get_user_role(self.session, shop_id, user_id)
        if not shop_user_role or shop_user_role not in allowed_shop_roles:
            raise PermissionDenied(message="You do not have authorization to modify this shop's data.")
            
        return shop

    # ==========================================
    # Shop Core
    # ==========================================

    async def list_building_shops(self, building_id: int, user_id: int, user_role: str):
        await self.buildings_service.get_building(building_id, user_id, user_role)
        return await self.shop_repo.get_by_building(self.session, building_id)

    async def create_shop(self, building_id: int, obj_in: ShopCreate, user_id: int, user_role: str):
        # 1. Authorize at the Building level
        await self.buildings_service.get_building(building_id, user_id, user_role)
        await self.buildings_service._check_permission(building_id, user_id, user_role, ["admin", "editor"])
        
        # 2. Verify spatial integrity: Does the node_id actually belong to this building?
        node = await self.node_repo.get_by_id(self.session, obj_in.node_id)
        if not node:
            raise ResourceNotFound(message="Target node not found.")
            
        floor = await self.floor_repo.get_by_id(self.session, node["floor_id"])
        
        # ADDED THIS CHECK: Guard against the floor returning None
        if not floor:
            raise ResourceNotFound(message="The floor associated with this node could not be found.")
            
        if floor.building_id != building_id:
            raise BadRequest(
                message="Spatial Violation: The provided node_id does not belong to a floor in this building."
            )
            
        return await self.shop_repo.create(self.session, building_id, obj_in)

    # ==========================================
    # Shop Hours
    # ==========================================

    async def add_shop_hour(self, shop_id: int, obj_in: ShopHourCreate, user_id: int, user_role: str):
        await self._verify_shop_mutation_access(shop_id, user_id, user_role)        
        try:
            # The async with automatically rolls back ONLY the savepoint if it fails
            async with self.session.begin_nested():
                return await self.hours_repo.create_hour(self.session, shop_id, obj_in)
        except IntegrityError:
            # DO NOT put await self.session.rollback() here!
            raise BadRequest(message=f"Operating hours for day {obj_in.day_of_week} already exist for this shop.")
        
    async def add_shop_exception(self, shop_id: int, obj_in: ShopHoursExceptionCreate, user_id: int, user_role: str):
        await self._verify_shop_mutation_access(shop_id, user_id, user_role)
        return await self.hours_repo.create_exception(self.session, shop_id, obj_in)

    # ==========================================
    # Promotions
    # ==========================================

    async def get_active_promotions(self, shop_id: int, user_id: int, user_role: str):
        # Just need read visibility
        await self.get_shop_with_visibility(shop_id, user_id, user_role)
        return await self.promo_repo.get_active_by_shop(self.session, shop_id)

    async def create_promotion(self, shop_id: int, obj_in: PromotionCreate, user_id: int, user_role: str):
        await self._verify_shop_mutation_access(shop_id, user_id, user_role)
        return await self.promo_repo.create(self.session, shop_id, obj_in)

    # ==========================================
    # Shop Access (RBAC)
    # ==========================================

    async def add_staff(self, shop_id: int, staff_in: ShopStaffAdd, current_user_id: int, current_user_role: str):
        # Capture the returned shop (which is guaranteed by the method to not be None)
        shop = await self._verify_shop_mutation_access(shop_id, current_user_id, current_user_role, allowed_shop_roles=["owner"])
        
        target_user = await self.identity_repo.get_user_by_email(staff_in.email)
        if not target_user:
            raise ResourceNotFound(message=f"No registered user found with email {staff_in.email}")
            
        existing_role = await self.access_repo.get_user_role(self.session, shop_id, target_user.id)
        if existing_role:
            raise BadRequest(message=f"User is already assigned to this shop as '{existing_role}'.")
            
        from src.buildings.schemas import BuildingAccessCreate
        from sqlalchemy.exc import IntegrityError
        
        try:
            # Use a savepoint to prevent aborting the main transaction if they already have access
            async with self.session.begin_nested():
                access_in = BuildingAccessCreate(user_id=target_user.id, role="viewer")
                await self.buildings_service.access_repo.grant_access(
                    self.session, shop.building_id, access_in
                )
        except IntegrityError:
            # They already have building access. The nested transaction rolled back safely.
            pass
            
        return await self.access_repo.add_staff(
            self.session, 
            shop_id=shop_id, 
            user_id=target_user.id, 
            role=staff_in.role
        )