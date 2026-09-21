from typing import Any, Dict, List
from fastapi import APIRouter, Depends, status, UploadFile, File

from src.core.security import get_current_token_payload
from src.core.dependencies import get_maps_service

from src.maps.service import MapsService
from src.maps.schemas import (
    FloorCreate, FloorOut,
    NodeCreate, NodeOut,
    EdgeCreate, EdgeOut,
    GraphBatchCreate, GraphBatchOut
)

router = APIRouter(tags=["Maps"])

# ==========================================
# Floors
# ==========================================

@router.get("/buildings/{building_id}/floors", response_model=List[FloorOut])
async def list_building_floors(
    building_id: int,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: MapsService = Depends(get_maps_service)
):
    """List all floors for a building, subject to visibility rules."""
    return await service.list_building_floors(
        building_id=building_id, 
        user_id=int(token_payload["user_id"]), 
        user_role=token_payload["role"]
    )

@router.post("/buildings/{building_id}/floors/upload", status_code=status.HTTP_200_OK)
async def upload_floor_image(
    building_id: int,
    file: UploadFile = File(...),
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: MapsService = Depends(get_maps_service)
):
    """
    Uploads a floor plan image (PNG/WebP), extracts dimensions, and returns the metadata.
    The frontend uses this response to populate the POST /floors payload.
    """
    return await service.upload_floor_image(
        building_id=building_id,
        file=file,
        user_id=int(token_payload["user_id"]),
        user_role=token_payload["role"]
    )

@router.post("/buildings/{building_id}/floors", response_model=FloorOut, status_code=status.HTTP_201_CREATED)
async def create_floor(
    building_id: int,
    obj_in: FloorCreate,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: MapsService = Depends(get_maps_service)
):
    """Add a floor to a building. Requires admin or editor privileges."""
    return await service.create_floor(
        building_id=building_id, 
        obj_in=obj_in, 
        user_id=int(token_payload["user_id"]), 
        user_role=token_payload["role"]
    )

# ==========================================
# Nodes
# ==========================================

@router.get("/floors/{floor_id}/nodes", response_model=List[NodeOut])
async def list_floor_nodes(
    floor_id: int,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: MapsService = Depends(get_maps_service)
):
    """List all spatial nodes for a specific floor."""
    return await service.list_floor_nodes(
        floor_id=floor_id, 
        user_id=int(token_payload["user_id"]), 
        user_role=token_payload["role"]
    )

@router.post("/floors/{floor_id}/nodes", response_model=NodeOut, status_code=status.HTTP_201_CREATED)
async def create_node(
    floor_id: int,
    obj_in: NodeCreate,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: MapsService = Depends(get_maps_service)
):
    """Add a point of interest or routing node to a floor."""
    return await service.create_node(
        floor_id=floor_id, 
        obj_in=obj_in, 
        user_id=int(token_payload["user_id"]), 
        user_role=token_payload["role"]
    )

# ==========================================
# Edges
# ==========================================

@router.get("/floors/{floor_id}/edges", response_model=List[EdgeOut])
async def list_floor_edges(
    floor_id: int,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: MapsService = Depends(get_maps_service)
):
    """Fetches all route segments originating on this floor."""
    return await service.list_floor_edges(
        floor_id=floor_id, 
        user_id=int(token_payload["user_id"]), 
        user_role=token_payload["role"]
    )

@router.post("/edges", response_model=EdgeOut, status_code=status.HTTP_201_CREATED)
async def create_edge(
    obj_in: EdgeCreate,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: MapsService = Depends(get_maps_service)
):
    """Connect two nodes to create a routing segment. Verifies floor access dynamically."""
    return await service.create_edge(
        obj_in=obj_in, 
        user_id=int(token_payload["user_id"]), 
        user_role=token_payload["role"]
    )

# ==========================================
# Batch Ingestion
# ==========================================

@router.post("/floors/{floor_id}/graph/batch", response_model=GraphBatchOut, status_code=status.HTTP_201_CREATED)
async def create_graph_batch(
    floor_id: int,
    obj_in: GraphBatchCreate,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: MapsService = Depends(get_maps_service)
):
    """
    Atomically ingests a batch of nodes and edges for a specific floor.
    Handles mapping temporary frontend IDs to permanent database IDs.
    """
    return await service.create_graph_batch(
        floor_id=floor_id,
        obj_in=obj_in,
        user_id=int(token_payload["user_id"]),
        user_role=token_payload["role"]
    )