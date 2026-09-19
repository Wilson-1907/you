from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, Json, EmailStr, field_validator

# ==========================================
# 1. Building Schemas
# ==========================================

class BuildingBase(BaseModel):
    name: str = Field(..., examples=["Westgate Mall"])
    is_public: bool = Field(default=True, description="Determines global view access")

class BuildingCreate(BuildingBase):
    boundary_geom: Optional[Dict[str, Any]] = Field(
        default=None, 
        description="GeoJSON Polygon dictionary for the building footprint"
    )

    @field_validator('boundary_geom')
    @classmethod
    def validate_geojson_polygon(cls, v):
        if v is None:
            return v
        if not isinstance(v, dict) or "type" not in v or "coordinates" not in v:
            raise ValueError("Invalid GeoJSON: must contain 'type' and 'coordinates'")
        
        if v["type"] == "Polygon":
            coords = v["coordinates"]
            # A valid GeoJSON Polygon must be a list of lists of coordinate pairs (depth 3)
            if not isinstance(coords, list) or not isinstance(coords[0], list) or not isinstance(coords[0][0], list):
                raise ValueError("Invalid GeoJSON: Polygon 'coordinates' must be an array of linear rings")
        return v

class BuildingUpdate(BaseModel):
    name: Optional[str] = None
    is_public: Optional[bool] = None

class BuildingBoundaryUpdate(BaseModel):
    boundary_geom: Dict[str, Any] = Field(
        ..., 
        description="GeoJSON Polygon dictionary for the building footprint"
    )

    @field_validator('boundary_geom')
    @classmethod
    def validate_geojson_polygon(cls, v):
        if not isinstance(v, dict) or "type" not in v or "coordinates" not in v:
            raise ValueError("Invalid GeoJSON: must contain 'type' and 'coordinates'")
        
        if v["type"] != "Polygon":
            raise ValueError("Boundary must be a Polygon geometry type")
            
        coords = v["coordinates"]
        # A valid GeoJSON Polygon must be a list of lists of coordinate pairs
        if not isinstance(coords, list) or not isinstance(coords[0], list) or not isinstance(coords[0][0], list):
            raise ValueError("Invalid GeoJSON: Polygon 'coordinates' must be an array of linear rings")
        return v

class BuildingOut(BuildingBase):
    id: int
    boundary_geom: Optional[Json[Any]] = None

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 2. Building Access Schemas
# ==========================================

class BuildingAccessCreate(BaseModel):
    user_id: int
    role: Literal["admin", "editor", "viewer"]

class BuildingAccessOut(BaseModel):
    id: int
    building_id: int
    user_id: int
    role: Literal["admin", "editor", "viewer"]

    model_config = ConfigDict(from_attributes=True)

class BuildingStaffOut(BaseModel):
    id: int
    building_id: int
    user_id: int
    role: Literal["admin", "editor", "viewer"]
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)

class BuildingStaffAdd(BaseModel):
    email: EmailStr
    role: Literal["admin", "editor", "viewer"] = Field(
        ..., 
        description="The permission level to grant the user for this building."
    )


# ==========================================
# 3. Access Point Schemas
# ==========================================

class AccessPointBase(BaseModel):
    name: str = Field(..., examples=["Main Entrance"])
    is_entrance: bool = True
    is_exit: bool = True
    node_id: int

class AccessPointCreate(AccessPointBase):
    geom: Dict[str, Any] = Field(
        ..., 
        description="GeoJSON Point dictionary for the real-world GPS location"
    )

class AccessPointUpdate(BaseModel):
    name: Optional[str] = None
    is_entrance: Optional[bool] = None
    is_exit: Optional[bool] = None
    node_id: Optional[int] = None
    geom: Optional[Dict[str, Any]] = None

class AccessPointOut(AccessPointBase):
    id: int
    building_id: int
    geom: Json[Any]

    model_config = ConfigDict(from_attributes=True)