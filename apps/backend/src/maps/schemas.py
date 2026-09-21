from typing import Any, Dict, Literal, Optional, List, Union
from pydantic import BaseModel, ConfigDict, Field, Json, field_validator

# ==========================================
# 1. Floor Schemas
# ==========================================

class FloorBase(BaseModel):
    floor_index: float = Field(..., description="Vertical routing order (e.g., -1.0, 0.0, 1.0)")
    floor_name: str = Field(..., examples=["Ground Floor", "Level 1", "B1"])
    is_default: bool = Field(default=False, description="Primary floor shown on load")
    
    image_url: Optional[str] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    
    offset_x: int = 0
    offset_y: int = 0
    scale_x: float = 1.0
    scale_y: float = 1.0
    
    scale_ppm: float = Field(..., description="Pixels Per Meter")

class FloorCreate(FloorBase):
    pass

class FloorUpdate(BaseModel):
    floor_index: Optional[float] = None
    floor_name: Optional[str] = None
    is_default: Optional[bool] = None
    image_url: Optional[str] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    offset_x: Optional[int] = None
    offset_y: Optional[int] = None
    scale_x: Optional[float] = None
    scale_y: Optional[float] = None
    scale_ppm: Optional[float] = None

class FloorOut(FloorBase):
    id: int
    building_id: int

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 2. Node Schemas
# ==========================================

class NodeBase(BaseModel):
    label: Optional[str] = Field(default=None, examples=["Men's Restroom", "Exit A"])
    node_type: Literal["destination", "intersection", "transition", "waypoint"]
    access_level: Literal["public", "staff", "post_security", "guest"] = "public"
    is_active: bool = True
    is_accessible: bool = True
    transition_group: Optional[str] = Field(default=None, examples=["Elevator Bank A"])

class NodeCreate(NodeBase):
    geom: Dict[str, Any] = Field(
        ..., 
        description="GeoJSON Point dictionary for pixel coordinates on the floor image"
    )

    @field_validator('geom')
    @classmethod
    def validate_geojson_point(cls, v):
        if not isinstance(v, dict) or "type" not in v or "coordinates" not in v:
            raise ValueError("Invalid GeoJSON: must contain 'type' and 'coordinates'")
            
        if v["type"] != "Point":
            raise ValueError("Node geometry must be a GeoJSON 'Point'")
            
        coords = v["coordinates"]
        if not isinstance(coords, list) or len(coords) != 2:
            raise ValueError("Invalid GeoJSON: Point 'coordinates' must be a list of two numbers [x, y]")
            
        if not all(isinstance(c, (int, float)) for c in coords):
            raise ValueError("Invalid GeoJSON: coordinates must be numeric")
            
        return v

class NodeUpdate(BaseModel):
    label: Optional[str] = None
    node_type: Optional[Literal["destination", "intersection", "transition", "waypoint"]] = None
    access_level: Optional[Literal["public", "staff", "post_security", "guest"]] = None
    is_active: Optional[bool] = None
    is_accessible: Optional[bool] = None
    transition_group: Optional[str] = None
    geom: Optional[Dict[str, Any]] = None

class NodeOut(NodeBase):
    id: int
    floor_id: int
    # Parses ST_AsGeoJSON string from Postgres back into a dictionary
    geom: Json[Any]

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 3. Edge Schemas
# ==========================================

class EdgeBase(BaseModel):
    source_node_id: int
    target_node_id: int
    weight: float = Field(..., description="Physical distance/cost for pgRouting")
    path_type: Literal["flat", "stairs", "elevator", "escalator", "ramp"]
    is_accessible: bool = True

class EdgeCreate(EdgeBase):
    pass

class EdgeUpdate(BaseModel):
    source_node_id: Optional[int] = None
    target_node_id: Optional[int] = None
    weight: Optional[float] = None
    path_type: Optional[Literal["flat", "stairs", "elevator", "escalator", "ramp"]] = None
    is_accessible: Optional[bool] = None

class EdgeOut(EdgeBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 4. Batch Ingestion Schemas (Unified Graph Payload)
# ==========================================

class NodeBatchCreate(NodeCreate):
    temp_id: str = Field(..., description="Temporary string ID assigned by the frontend (e.g., 'temp_node_1')")

class EdgeBatchCreate(BaseModel):
    # Overriding the int fields from EdgeBase to accept Union[int, str]
    # This allows edges to reference either existing DB ints (42) or new frontend temp_ids ("temp_node_1")
    source_node_id: Union[int, str]
    target_node_id: Union[int, str]
    weight: float
    path_type: Literal["flat", "stairs", "elevator", "escalator", "ramp"]
    is_accessible: bool = True

class GraphBatchCreate(BaseModel):
    nodes: List[NodeBatchCreate]
    edges: List[EdgeBatchCreate]

class GraphBatchOut(BaseModel):
    nodes: List[NodeOut]
    edges: List[EdgeOut]