from src.super_admin.repository import SuperAdminRepository

class SuperAdminService:
    def __init__(self, repo: SuperAdminRepository):
        self.repo = repo

    async def get_facilities_overview(self):
        """
        Fetches the aggregated God-Mode metrics for all facilities.
        The returned SQLAlchemy Row objects will be parsed by Pydantic in the router.
        """
        return await self.repo.get_all_facilities_metrics()