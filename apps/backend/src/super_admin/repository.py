from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.buildings.models import Building
from src.business.models import Shop
from src.maps.models import Floor, Node

class SuperAdminRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_all_facilities_metrics(self):
        # 1. Subquery for Floors
        floor_stmt = (
            select(func.count(Floor.id))
            .where(Floor.building_id == Building.id)
            .scalar_subquery()
        )

        # 2. Subquery for Shops
        shop_stmt = (
            select(func.count(Shop.id))
            .where(Shop.building_id == Building.id)
            .scalar_subquery()
        )

        # 3. Subquery for Total Nodes (requires joining Floor to bridge Building -> Node)
        total_nodes_stmt = (
            select(func.count(Node.id))
            .join(Floor, Node.floor_id == Floor.id)
            .where(Floor.building_id == Building.id)
            .scalar_subquery()
        )

        # 4. Subquery for Active Nodes
        active_nodes_stmt = (
            select(func.count(Node.id))
            .join(Floor, Node.floor_id == Floor.id)
            .where(Floor.building_id == Building.id)
            .where(Node.is_active == True)
            .scalar_subquery()
        )

        # 5. The Main Aggregation Query
        stmt = select(
            Building.id,
            Building.name,
            Building.is_public,
            floor_stmt.label("floor_count"),
            shop_stmt.label("shop_count"),
            total_nodes_stmt.label("total_nodes"),
            active_nodes_stmt.label("active_nodes")
        )

        # Execute and return the SQLAlchemy Row objects
        result = await self.session.execute(stmt)
        return result.all()