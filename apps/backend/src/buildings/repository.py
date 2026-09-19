import json
from typing import Sequence
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.buildings.models import Building, BuildingAccess, AccessPoint
from src.buildings.schemas import (
    BuildingCreate, BuildingUpdate, BuildingBoundaryUpdate,
    BuildingAccessCreate, AccessPointCreate
)
from src.identity.models import User

class BuildingRepository:
    async def count_all(self, session: AsyncSession) -> int:
        stmt = select(func.count()).select_from(Building)
        result = await session.execute(stmt)
        return result.scalar_one()

    async def create(self, session: AsyncSession, obj_in: BuildingCreate):
        db_obj = Building(
            name=obj_in.name,
            is_public=obj_in.is_public
        )
        if obj_in.boundary_geom:
            db_obj.boundary_geom = func.ST_GeomFromGeoJSON(json.dumps(obj_in.boundary_geom))
            
        session.add(db_obj)
        await session.flush()
        
        # Re-fetch to apply ST_AsGeoJSON serialization to the returned object
        return await self.get_by_id(session, db_obj.id)
        
    async def get_by_id(self, session: AsyncSession, building_id: int):
        """Raw fetch for internal service use only. Bypasses visibility rules."""
        stmt = select(
            Building.id,
            Building.name,
            Building.is_public,
            func.ST_AsGeoJSON(Building.boundary_geom).label("boundary_geom")
        ).where(Building.id == building_id)
        
        result = await session.execute(stmt)
        return result.mappings().first()

    async def get_visible_by_id(self, session: AsyncSession, building_id: int, user_id: int, is_super_admin: bool):
        """API-facing fetch. Enforces ADR-023 visibility at the database engine level."""
        base_stmt = select(
            Building.id,
            Building.name,
            Building.is_public,
            func.ST_AsGeoJSON(Building.boundary_geom).label("boundary_geom")
        ).where(Building.id == building_id)
        
        if is_super_admin:
            stmt = base_stmt
        else:
            # Join the access table ONLY for this specific user
            stmt = base_stmt.outerjoin(
                BuildingAccess, 
                (Building.id == BuildingAccess.building_id) & (BuildingAccess.user_id == user_id)
            ).where(
                (Building.is_public == True) | 
                (BuildingAccess.user_id.is_not(None))
            )
            
        result = await session.execute(stmt)
        return result.mappings().first()
        
    async def update(self, session: AsyncSession, building_id: int, obj_in: BuildingUpdate):
        """Handles standard metadata updates only. Decoupled from spatial updates."""
        update_data = obj_in.model_dump(exclude_unset=True)
            
        if update_data:
            stmt = update(Building).where(Building.id == building_id).values(**update_data)
            await session.execute(stmt)
            await session.flush()
            
        return await self.get_by_id(session, building_id)

    async def update_boundary(self, session: AsyncSession, building_id: int, obj_in: BuildingBoundaryUpdate):
        """Dedicated method for heavy PostGIS spatial updates."""
        geom_val = func.ST_GeomFromGeoJSON(json.dumps(obj_in.boundary_geom))
        
        stmt = update(Building).where(Building.id == building_id).values(boundary_geom=geom_val)
        await session.execute(stmt)
        await session.flush()
        
        return await self.get_by_id(session, building_id)

    async def get_visible(self, session: AsyncSession, user_id: int, is_super_admin: bool) -> Sequence:
        base_stmt = select(
            Building.id,
            Building.name,
            Building.is_public,
            func.ST_AsGeoJSON(Building.boundary_geom).label("boundary_geom")
        )
        
        if is_super_admin:
            stmt = base_stmt
        else:
            # Fetch if it is public OR if the user is in the junction table
            stmt = base_stmt.outerjoin(
                BuildingAccess, Building.id == BuildingAccess.building_id
            ).where(
                (Building.is_public == True) | 
                (BuildingAccess.user_id == user_id)
            ).distinct()
            
        result = await session.execute(stmt)
        return result.mappings().all()


class BuildingAccessRepository:
    async def grant_access(self, session: AsyncSession, building_id: int, obj_in: BuildingAccessCreate):
        db_obj = BuildingAccess(
            building_id=building_id,
            user_id=obj_in.user_id,
            role=obj_in.role
        )
        session.add(db_obj)
        await session.flush()
        return db_obj
        
    async def get_user_role(self, session: AsyncSession, building_id: int, user_id: int) -> str | None:
        stmt = select(BuildingAccess.role).where(
            BuildingAccess.building_id == building_id,
            BuildingAccess.user_id == user_id
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
        
    async def get_building_staff(self, session: AsyncSession, building_id: int) -> Sequence:
        stmt = select(
            BuildingAccess.id,
            BuildingAccess.building_id,
            BuildingAccess.user_id,
            BuildingAccess.role,
            User.email
        ).join(User, User.id == BuildingAccess.user_id).where(
            BuildingAccess.building_id == building_id
        )
        result = await session.execute(stmt)
        return result.mappings().all()


class AccessPointRepository:
    async def create(self, session: AsyncSession, building_id: int, obj_in: AccessPointCreate):
        db_obj = AccessPoint(
            building_id=building_id,
            name=obj_in.name,
            is_entrance=obj_in.is_entrance,
            is_exit=obj_in.is_exit,
            node_id=obj_in.node_id,
            geom=func.ST_GeomFromGeoJSON(json.dumps(obj_in.geom))
        )
        session.add(db_obj)
        await session.flush()
        return await self.get_by_id(session, db_obj.id)
        
    async def get_by_id(self, session: AsyncSession, access_point_id: int):
        stmt = select(
            AccessPoint.id,
            AccessPoint.building_id,
            AccessPoint.name,
            AccessPoint.is_entrance,
            AccessPoint.is_exit,
            AccessPoint.node_id,
            func.ST_AsGeoJSON(AccessPoint.geom).label("geom")
        ).where(AccessPoint.id == access_point_id)
        
        result = await session.execute(stmt)
        return result.mappings().first()
        
    async def get_by_building(self, session: AsyncSession, building_id: int) -> Sequence:
        stmt = select(
            AccessPoint.id,
            AccessPoint.building_id,
            AccessPoint.name,
            AccessPoint.is_entrance,
            AccessPoint.is_exit,
            AccessPoint.node_id,
            func.ST_AsGeoJSON(AccessPoint.geom).label("geom")
        ).where(AccessPoint.building_id == building_id)
        
        result = await session.execute(stmt)
        return result.mappings().all()

    async def verify_node_belongs_to_building(self, session: AsyncSession, node_id: int, building_id: int) -> bool:
            """Verifies a node belongs to a floor within the specified building."""
            from src.maps.models import Floor, Node # Local import to avoid circular dependencies if any
            
            stmt = select(Floor.building_id).join(
                Node, Node.floor_id == Floor.id
            ).where(
                Node.id == node_id
            )
            
            result = await session.execute(stmt)
            node_building_id = result.scalar_one_or_none()
            
            return node_building_id == building_id