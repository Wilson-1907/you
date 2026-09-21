import os
import io
import time
from PIL import Image
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ResourceNotFound, PermissionDenied, BadRequest
from src.maps.schemas import FloorCreate, NodeCreate, EdgeCreate, GraphBatchCreate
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
        return await self.node_repo.get_node_metrics(self.session)

    async def _verify_floor_access(self, floor_id: int, user_id: int, user_role: str, requires_edit: bool = False):
        floor = await self.floor_repo.get_by_id(self.session, floor_id)
        if not floor:
            raise ResourceNotFound(message="Floor not found.")
            
        await self.buildings_service.get_building(floor.building_id, user_id, user_role)
        
        if requires_edit:
            await self.buildings_service._check_permission(
                floor.building_id, user_id, user_role, ["admin", "editor"]
            )
            
        return floor

    # ==========================================
    # Floors
    # ==========================================
    
    async def list_building_floors(self, building_id: int, user_id: int, user_role: str):
        await self.buildings_service.get_building(building_id, user_id, user_role)
        return await self.floor_repo.get_by_building(self.session, building_id)

    async def upload_floor_image(self, building_id: int, file: UploadFile, user_id: int, user_role: str) -> dict:
        await self.buildings_service._check_permission(
            building_id, user_id, user_role, ["admin", "editor"]
        )

        allowed_types = ["image/png", "image/webp"]
        if file.content_type not in allowed_types:
            raise BadRequest(message="Invalid file type. Only PNG and WebP are supported.")

        contents = await file.read()
        try:
            with Image.open(io.BytesIO(contents)) as img:
                width, height = img.size
        except Exception:
            raise BadRequest(message="Could not read image dimensions. File may be corrupted.")

        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        upload_dir = os.path.join(base_dir, "static", "maps")
        os.makedirs(upload_dir, exist_ok=True)

        original_name = file.filename or "unnamed_floor.webp"
        timestamp = int(time.time())
        safe_filename = f"b{building_id}_{timestamp}_{original_name.replace(' ', '_')}"
        file_path = os.path.join(upload_dir, safe_filename)
        
        with open(file_path, "wb") as f:
            f.write(contents)

        return {
            "image_url": f"/static/maps/{safe_filename}",
            "image_width": width,
            "image_height": height
        }

    async def create_floor(self, building_id: int, obj_in: FloorCreate, user_id: int, user_role: str):
        await self.buildings_service.get_building(building_id, user_id, user_role)
        await self.buildings_service._check_permission(building_id, user_id, user_role, ["admin", "editor"])
        return await self.floor_repo.create(self.session, building_id, obj_in)

    # ==========================================
    # Nodes & Edges (Standard)
    # ==========================================
    
    async def list_floor_nodes(self, floor_id: int, user_id: int, user_role: str):
        await self._verify_floor_access(floor_id, user_id, user_role)
        return await self.node_repo.get_by_floor(self.session, floor_id)

    async def create_node(self, floor_id: int, obj_in: NodeCreate, user_id: int, user_role: str):
        await self._verify_floor_access(floor_id, user_id, user_role, requires_edit=True)
        return await self.node_repo.create(self.session, floor_id, obj_in)

    async def list_floor_edges(self, floor_id: int, user_id: int, user_role: str):
        await self._verify_floor_access(floor_id, user_id, user_role)
        return await self.edge_repo.get_by_floor(self.session, floor_id)

    async def create_edge(self, obj_in: EdgeCreate, user_id: int, user_role: str):
        source_node = await self.node_repo.get_by_id(self.session, obj_in.source_node_id)
        if not source_node:
            raise ResourceNotFound(message="Source node not found.")
            
        target_node = await self.node_repo.get_by_id(self.session, obj_in.target_node_id)
        if not target_node:
            raise ResourceNotFound(message="Target node not found.")
            
        source_floor = await self._verify_floor_access(source_node["floor_id"], user_id, user_role, requires_edit=True)
        
        target_floor = await self.floor_repo.get_by_id(self.session, target_node["floor_id"])
        if not target_floor or target_floor.building_id != source_floor.building_id:
            raise BadRequest(message="Security violation: Cannot create an edge to a node in a different building.")
        
        return await self.edge_repo.create(self.session, obj_in)

    # ==========================================
    # Batch Graph Operations
    # ==========================================

    async def create_graph_batch(self, floor_id: int, obj_in: GraphBatchCreate, user_id: int, user_role: str) -> dict:
        """
        Ingests a batch of nodes and edges. Commits are handled automatically by the get_db dependency.
        """
        # 1. Gatekeeper check
        await self._verify_floor_access(floor_id, user_id, user_role, requires_edit=True)

        # 2. Pre-flight Validation: Ensure all string temp_ids exist in the payload
        provided_temp_ids = {node.temp_id for node in obj_in.nodes}
        
        for edge in obj_in.edges:
            if isinstance(edge.source_node_id, str) and edge.source_node_id not in provided_temp_ids:
                raise BadRequest(message=f"Edge references invalid temporary source ID: {edge.source_node_id}")
            if isinstance(edge.target_node_id, str) and edge.target_node_id not in provided_temp_ids:
                raise BadRequest(message=f"Edge references invalid temporary target ID: {edge.target_node_id}")

        # 3. Execute the atomic batch creation via the repository
        # If this raises an exception, the get_db dependency will automatically roll back.
        created_nodes, created_edges = await self.node_repo.create_graph_batch(self.session, floor_id, obj_in)
        
        return {
            "nodes": created_nodes,
            "edges": created_edges
        }