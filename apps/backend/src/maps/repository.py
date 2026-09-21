import json
from typing import Sequence, Dict, Tuple, List
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.maps.models import Floor, Node, Edge
from src.maps.schemas import FloorCreate, NodeCreate, EdgeCreate, GraphBatchCreate
from src.core.exceptions import BadRequest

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

    async def create_graph_batch(self, session: AsyncSession, floor_id: int, graph_data: GraphBatchCreate) -> Tuple[List[dict], List[Edge]]:
        """
        Executes the Unified Graph Payload as a single atomic operation.
        Expects the service layer to handle the final commit.
        """
        # 1. Prepare and insert Nodes
        db_nodes: List[Node] = []
        temp_id_map: Dict[str, Node] = {}
        
        for node_in in graph_data.nodes:
            geom_dict = node_in.geom
            dump = node_in.model_dump(exclude={"geom", "temp_id"})
            
            db_node = Node(
                floor_id=floor_id,
                geom=func.ST_SetSRID(func.ST_GeomFromGeoJSON(json.dumps(geom_dict)), 0),
                **dump
            )
            db_nodes.append(db_node)
            temp_id_map[node_in.temp_id] = db_node

        # Add nodes and flush to generate real PostgreSQL integer IDs
        session.add_all(db_nodes)
        await session.flush()

        # 2. Build the translation dictionary mapping {"temp_node_1": 42}
        resolved_id_map = {temp_id: db_node.id for temp_id, db_node in temp_id_map.items()}

        # 3. Prepare and insert Edges
        db_edges: List[Edge] = []
        for edge_in in graph_data.edges:
            # Resolve source ID (might be int or str)
            source_id = edge_in.source_node_id
            if isinstance(source_id, str):
                if source_id not in resolved_id_map:
                    raise BadRequest(message=f"Invalid temporary ID reference: {source_id}")
                source_id = resolved_id_map[source_id]

            # Resolve target ID (might be int or str)
            target_id = edge_in.target_node_id
            if isinstance(target_id, str):
                if target_id not in resolved_id_map:
                    raise BadRequest(message=f"Invalid temporary ID reference: {target_id}")
                target_id = resolved_id_map[target_id]

            dump = edge_in.model_dump(exclude={"source_node_id", "target_node_id"})
            db_edge = Edge(
                source_node_id=source_id,
                target_node_id=target_id,
                **dump
            )
            db_edges.append(db_edge)

        # Add edges and flush
        session.add_all(db_edges)
        await session.flush()

        # 4. Re-fetch nodes to properly serialize the ST_AsGeoJSON geometries for the response
        created_node_ids = [node.id for node in db_nodes]
        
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
        ).where(Node.id.in_(created_node_ids))
        
        result = await session.execute(stmt)
        serialized_nodes = result.mappings().all()

        # [FIX] Cast RowMappings to pure dicts to satisfy Pylance
        return [dict(row) for row in serialized_nodes], db_edges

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