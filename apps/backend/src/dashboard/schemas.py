from pydantic import BaseModel

class NodeMetrics(BaseModel):
    total: int
    active: int

class DashboardMetricsResponse(BaseModel):
    total_facilities: int
    total_users: int
    nodes: NodeMetrics