from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.base import get_db

# Repositories
from src.identity.repository import IdentityRepository
from src.buildings.repository import BuildingRepository, BuildingAccessRepository, AccessPointRepository
from src.business.repository import ShopRepository, ShopHoursRepository, PromotionRepository, ShopAccessRepository
from src.maps.repository import FloorRepository, NodeRepository, EdgeRepository
from src.super_admin.repository import SuperAdminRepository

# Services
from src.identity.service import IdentityService
from src.buildings.service import BuildingsService
from src.business.service import BusinessService
from src.maps.service import MapsService
from src.super_admin.service import SuperAdminService


def get_identity_service(session: AsyncSession = Depends(get_db)) -> IdentityService:
    return IdentityService(repository=IdentityRepository(session))


def get_buildings_service(session: AsyncSession = Depends(get_db)) -> BuildingsService:
    return BuildingsService(
        session=session,
        building_repo=BuildingRepository(),
        access_repo=BuildingAccessRepository(),
        ap_repo=AccessPointRepository(),
        identity_repo=IdentityRepository(session)
    )


def get_maps_service(
    session: AsyncSession = Depends(get_db),
    buildings_service: BuildingsService = Depends(get_buildings_service)
) -> MapsService:
    return MapsService(
        session=session,
        floor_repo=FloorRepository(),
        node_repo=NodeRepository(),
        edge_repo=EdgeRepository(),
        buildings_service=buildings_service
    )


def get_business_service(
    session: AsyncSession = Depends(get_db),
    buildings_service: BuildingsService = Depends(get_buildings_service)
) -> BusinessService:
    return BusinessService(
        session=session,
        shop_repo=ShopRepository(),
        hours_repo=ShopHoursRepository(),
        promo_repo=PromotionRepository(),
        access_repo=ShopAccessRepository(),
        buildings_service=buildings_service,
        node_repo=NodeRepository(),
        floor_repo=FloorRepository(),
        identity_repo=IdentityRepository(session)
    )


def get_super_admin_service(session: AsyncSession = Depends(get_db)) -> SuperAdminService:
    return SuperAdminService(repo=SuperAdminRepository(session))