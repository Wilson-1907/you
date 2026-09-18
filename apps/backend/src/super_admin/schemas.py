from pydantic import BaseModel, ConfigDict

class FacilityAdminResponse(BaseModel):
    id: int
    name: str
    is_public: bool
    floor_count: int
    shop_count: int
    total_nodes: int
    active_nodes: int
    
    # Enables Pydantic to cleanly parse the SQLAlchemy Row objects returned by our custom query
    model_config = ConfigDict(from_attributes=True)