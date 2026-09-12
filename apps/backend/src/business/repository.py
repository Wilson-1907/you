from typing import Sequence
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.business.models import Shop, ShopHour, ShopHoursException, Promotion, ShopAccess
from src.business.schemas import (
    ShopCreate, ShopHourCreate, 
    ShopHoursExceptionCreate, PromotionCreate
)

class ShopRepository:
    async def create(self, session: AsyncSession, building_id: int, obj_in: ShopCreate):
        db_obj = Shop(
            building_id=building_id,
            **obj_in.model_dump()
        )
        session.add(db_obj)
        await session.flush()
        return db_obj
        
    async def get_by_id(self, session: AsyncSession, shop_id: int):
        stmt = select(Shop).where(Shop.id == shop_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
        
    async def get_by_building(self, session: AsyncSession, building_id: int) -> Sequence[Shop]:
        stmt = select(Shop).where(Shop.building_id == building_id).order_by(Shop.name)
        result = await session.execute(stmt)
        return result.scalars().all()


class ShopHoursRepository:
    async def create_hour(self, session: AsyncSession, shop_id: int, obj_in: ShopHourCreate):
        db_obj = ShopHour(
            shop_id=shop_id,
            **obj_in.model_dump()
        )
        session.add(db_obj)
        await session.flush()
        return db_obj

    async def get_hours_by_shop(self, session: AsyncSession, shop_id: int) -> Sequence[ShopHour]:
        stmt = select(ShopHour).where(ShopHour.shop_id == shop_id).order_by(ShopHour.day_of_week)
        result = await session.execute(stmt)
        return result.scalars().all()

    async def create_exception(self, session: AsyncSession, shop_id: int, obj_in: ShopHoursExceptionCreate):
        db_obj = ShopHoursException(
            shop_id=shop_id,
            **obj_in.model_dump()
        )
        session.add(db_obj)
        await session.flush()
        return db_obj

    async def get_exceptions_by_shop(self, session: AsyncSession, shop_id: int) -> Sequence[ShopHoursException]:
        # Typically we only care about future or current exceptions
        stmt = select(ShopHoursException).where(
            and_(
                ShopHoursException.shop_id == shop_id,
                ShopHoursException.exception_date >= func.current_date()
            )
        ).order_by(ShopHoursException.exception_date)
        
        result = await session.execute(stmt)
        return result.scalars().all()


class PromotionRepository:
    async def create(self, session: AsyncSession, shop_id: int, obj_in: PromotionCreate):
        db_obj = Promotion(
            shop_id=shop_id,
            **obj_in.model_dump()
        )
        session.add(db_obj)
        await session.flush()
        return db_obj

    async def get_active_by_shop(self, session: AsyncSession, shop_id: int) -> Sequence[Promotion]:
        # Enforce the time range strictly at the database level
        stmt = select(Promotion).where(
            and_(
                Promotion.shop_id == shop_id,
                Promotion.is_active == True,
                Promotion.start_time <= func.now(),
                Promotion.end_time >= func.now()
            )
        ).order_by(Promotion.end_time.asc())
        
        result = await session.execute(stmt)
        return result.scalars().all()


class ShopAccessRepository:
    async def add_staff(self, session: AsyncSession, shop_id: int, user_id: int, role: str):
        db_obj = ShopAccess(
            shop_id=shop_id,
            user_id=user_id,
            role=role
        )
        session.add(db_obj)
        await session.flush()
        return db_obj
        
    async def get_user_role(self, session: AsyncSession, shop_id: int, user_id: int) -> str | None:
        stmt = select(ShopAccess.role).where(
            and_(
                ShopAccess.shop_id == shop_id,
                ShopAccess.user_id == user_id
            )
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()