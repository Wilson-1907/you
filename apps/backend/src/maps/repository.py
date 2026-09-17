import json
from typing import Sequence
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.maps.models import Floor, Node, Edge
from src.maps.schemas import FloorCreate, NodeCreate, EdgeCreate

class FloorRepository:
    async def create(self, session: AsyncSession, building_id: int, obj_in: FloorCreate):
        # Prevent unique constraint violation on the partial index
        if obj_in.is_default:
            stmt = update(Floor).where(
                Floor.building_id == building_id,
                Floor.is_default == True
            ).values(is_default=False)
            await session.execute(stmt)

        db_obj = Floor(
            building_id=building_id,
            **obj_in.model_dump()
        )
        session.add(db_obj)
        await session.flush()
        return db_obj
        
    async def get_by_id(self, session: AsyncSession, floor_id: int):
        stmt = select(Floor).where(Floor.id == floor_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
        
    async def get_by_building(self, session: AsyncSession, building_id: int) -> Sequence[Floor]:
        stmt = select(Floor).where(
            Floor.building_id == building_id
        ).order_by(Floor.floor_index.asc())
        
        result = await session.execute(stmt)
        return result.scalars().all()

class NodeRepository:
    async def get_node_metrics(self, session: AsyncSession) -> dict[str, int]:
        """Fetches total and active nodes in a single PostgreSQL query."""
        stmt = select(
            func.count(Node.id).label("total"),
            func.count(Node.id).filter(Node.is_active == True).label("active")
        )
        result = await session.execute(stmt)
        row = result.first()

        if row is None:
            return {"total": 0, "active": 0}
        
        return {
            "total": row.total or 0,
            "active": row.active or 0
        }

    async def create(self, session: AsyncSession, floor_id: int, obj_in: NodeCreate):
        geom_dict = obj_in.geom
        dump = obj_in.model_dump(exclude={"geom"})
        
        db_obj = Node(
            floor_id=floor_id,
            # Wrap standard GeoJSON in ST_SetSRID(..., 0) for pixel coordinates
            geom=func.ST_SetSRID(func.ST_GeomFromGeoJSON(json.dumps(geom_dict)), 0),
            **dump
        )
        session.add(db_obj)
        await session.flush()
        
        # Re-fetch to apply ST_AsGeoJSON serialization to the returned object
        return await self.get_by_id(session, db_obj.id)
        
    async def get_by_id(self, session: AsyncSession, node_id: int):
        stmt = select(
            Node.id,
            Node.floor_id,
            Node.label,
            Node.node_type,
            Node.access_level,
            Node.is_active,
            Node.is_accessible,
            Node.transition_group,
            func.ST_AsGeoJSON(Node.geom).label("geom")
        ).where(Node.id == node_id)
        
        result = await session.execute(stmt)
        return result.mappings().first()
        
    async def get_by_floor(self, session: AsyncSession, floor_id: int) -> Sequence:
        stmt = select(
            Node.id,
            Node.floor_id,
            Node.label,
            Node.node_type,
            Node.access_level,
            Node.is_active,
            Node.is_accessible,
            Node.transition_group,
            func.ST_AsGeoJSON(Node.geom).label("geom")
        ).where(Node.floor_id == floor_id)
        
        result = await session.execute(stmt)
        return result.mappings().all()

class EdgeRepository:
    async def create(self, session: AsyncSession, obj_in: EdgeCreate):
        db_obj = Edge(**obj_in.model_dump())
        session.add(db_obj)
        await session.flush()
        return db_obj
        
    async def get_by_id(self, session: AsyncSession, edge_id: int):
        stmt = select(Edge).where(Edge.id == edge_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
        
    async def get_by_floor(self, session: AsyncSession, floor_id: int) -> Sequence[Edge]:
        # Edges don't have a floor_id (they can connect multiple floors).
        # We join the Node table to fetch any edge where the source node originates on this floor.
        stmt = select(Edge).join(
            Node, Edge.source_node_id == Node.id
        ).where(
            Node.floor_id == floor_id
        ).distinct()
        
        result = await session.execute(stmt)
        return result.scalars().all()