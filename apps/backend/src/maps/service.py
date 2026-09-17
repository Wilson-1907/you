from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ResourceNotFound, PermissionDenied, BadRequest
from src.maps.schemas import FloorCreate, NodeCreate, EdgeCreate
from src.maps.repository import FloorRepository, NodeRepository, EdgeRepository
from src.buildings.service import BuildingsService

class MapsService:
    def __init__(
        self,
        session: AsyncSession,
        floor_repo: FloorRepository,
        node_repo: NodeRepository,
        edge_repo: EdgeRepository,
        buildings_service: BuildingsService
    ):
        self.session = session
        self.floor_repo = floor_repo
        self.node_repo = node_repo
        self.edge_repo = edge_repo
        self.buildings_service = buildings_service

    async def get_total_node_metrics(self) -> dict[str, int]:
        """Internal metric aggregation method. Orchestrated by Dashboard domain."""
        return await self.node_repo.get_node_metrics(self.session)

    async def _verify_floor_access(self, floor_id: int, user_id: int, user_role: str, requires_edit: bool = False):
        """
        Gatekeeper for all Floor, Node, and Edge operations.
        Cascades upwards to enforce ADR-023 (Zero-Knowledge) at the Building level.
        """
        floor = await self.floor_repo.get_by_id(self.session, floor_id)
        if not floor:
            raise ResourceNotFound(message="Floor not found.")
            
        # 1. Enforce Zero-Knowledge Visibility 
        await self.buildings_service.get_building(floor.building_id, user_id, user_role)
        
        # 2. Enforce modification permissions if requested
        if requires_edit:
            await self.buildings_service._check_permission(
                floor.building_id, user_id, user_role, ["admin", "editor"]
            )
            
        return floor

    # ==========================================
    # Floors
    # ==========================================
    
    async def list_building_floors(self, building_id: int, user_id: int, user_role: str):
        # Implicitly enforces 404 Zero-Knowledge if blocked
        await self.buildings_service.get_building(building_id, user_id, user_role)
        return await self.floor_repo.get_by_building(self.session, building_id)

    async def create_floor(self, building_id: int, obj_in: FloorCreate, user_id: int, user_role: str):
        await self.buildings_service.get_building(building_id, user_id, user_role)
        await self.buildings_service._check_permission(building_id, user_id, user_role, ["admin", "editor"])
        return await self.floor_repo.create(self.session, building_id, obj_in)

    # ==========================================
    # Nodes
    # ==========================================
    
    async def list_floor_nodes(self, floor_id: int, user_id: int, user_role: str):
        await self._verify_floor_access(floor_id, user_id, user_role)
        return await self.node_repo.get_by_floor(self.session, floor_id)

    async def create_node(self, floor_id: int, obj_in: NodeCreate, user_id: int, user_role: str):
        await self._verify_floor_access(floor_id, user_id, user_role, requires_edit=True)
        return await self.node_repo.create(self.session, floor_id, obj_in)

    # ==========================================
    # Edges
    # ==========================================
    
    async def list_floor_edges(self, floor_id: int, user_id: int, user_role: str):
        await self._verify_floor_access(floor_id, user_id, user_role)
        return await self.edge_repo.get_by_floor(self.session, floor_id)

    async def create_edge(self, obj_in: EdgeCreate, user_id: int, user_role: str):
        # Verify the source node exists
        source_node = await self.node_repo.get_by_id(self.session, obj_in.source_node_id)
        if not source_node:
            raise ResourceNotFound(message="Source node not found.")
            
        # Verify the target node exists
        target_node = await self.node_repo.get_by_id(self.session, obj_in.target_node_id)
        if not target_node:
            raise ResourceNotFound(message="Target node not found.")
            
        # Secure the mutation based on the source node's floor/building
        source_floor = await self._verify_floor_access(source_node["floor_id"], user_id, user_role, requires_edit=True)
        
        # PREVENT CROSS-BUILDING WORMHOLE (IDOR)
        # Fetch the target floor and ensure it belongs to the same building as the source floor
        target_floor = await self.floor_repo.get_by_id(self.session, target_node["floor_id"])
        if not target_floor or target_floor.building_id != source_floor.building_id:
            raise BadRequest(message="Security violation: Cannot create an edge to a node in a different building.")
        
        return await self.edge_repo.create(self.session, obj_in)