from typing import Any, Dict, List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.base import get_db
from src.core.security import get_current_token_payload
from src.identity.repository import IdentityRepository
from src.buildings.repository import BuildingRepository, BuildingAccessRepository, AccessPointRepository
from src.buildings.service import BuildingsService
from src.maps.repository import FloorRepository, NodeRepository, EdgeRepository
from src.maps.service import MapsService
from src.maps.schemas import (
    FloorCreate, FloorOut,
    NodeCreate, NodeOut,
    EdgeCreate, EdgeOut
)

router = APIRouter(tags=["Maps"])

def get_maps_service(session: AsyncSession = Depends(get_db)) -> MapsService:
    """Wires up the nested dependencies required for the Maps Service."""
    buildings_service = BuildingsService(
        session=session,
        building_repo=BuildingRepository(),
        access_repo=BuildingAccessRepository(),
        ap_repo=AccessPointRepository(),
        identity_repo=IdentityRepository(session)
    )
    
    return MapsService(
        session=session,
        floor_repo=FloorRepository(),
        node_repo=NodeRepository(),
        edge_repo=EdgeRepository(),
        buildings_service=buildings_service
    )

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