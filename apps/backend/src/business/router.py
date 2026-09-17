from typing import Any, Dict, List
from fastapi import APIRouter, Depends, status

from src.core.security import get_current_token_payload
from src.core.dependencies import get_business_service

from src.business.service import BusinessService
from src.business.schemas import (
    ShopCreate, ShopOut,
    ShopHourCreate, ShopHourOut,
    ShopHoursExceptionCreate, ShopHoursExceptionOut,
    PromotionCreate, PromotionOut,
    ShopStaffAdd, ShopStaffOut
)

router = APIRouter(tags=["Business"])

# ==========================================
# Building-Level Shop Operations
# ==========================================

@router.get("/buildings/{building_id}/shops", response_model=List[ShopOut])
async def list_building_shops(
    building_id: int,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BusinessService = Depends(get_business_service)
):
    """List all shops inside a building, enforcing building visibility rules."""
    return await service.list_building_shops(
        building_id=building_id,
        user_id=int(token_payload["user_id"]),
        user_role=token_payload["role"]
    )

@router.post("/buildings/{building_id}/shops", response_model=ShopOut, status_code=status.HTTP_201_CREATED)
async def create_shop(
    building_id: int,
    obj_in: ShopCreate,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BusinessService = Depends(get_business_service)
):
    """Add a new shop. Verifies spatial integrity of the node_id to the building."""
    return await service.create_shop(
        building_id=building_id,
        obj_in=obj_in,
        user_id=int(token_payload["user_id"]),
        user_role=token_payload["role"]
    )

# ==========================================
# Shop-Level Operations
# ==========================================

@router.get("/shops/{shop_id}", response_model=ShopOut)
async def get_shop(
    shop_id: int,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BusinessService = Depends(get_business_service)
):
    """Retrieve shop details, cascading visibility checks upwards."""
    return await service.get_shop_with_visibility(
        shop_id=shop_id,
        user_id=int(token_payload["user_id"]),
        user_role=token_payload["role"]
    )

@router.post("/shops/{shop_id}/hours", response_model=ShopHourOut, status_code=status.HTTP_201_CREATED)
async def add_shop_hour(
    shop_id: int,
    obj_in: ShopHourCreate,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BusinessService = Depends(get_business_service)
):
    """Set standard operating hours for a specific day. Requires Shop Manager/Owner or Building Admin."""
    return await service.add_shop_hour(
        shop_id=shop_id,
        obj_in=obj_in,
        user_id=int(token_payload["user_id"]),
        user_role=token_payload["role"]
    )

@router.post("/shops/{shop_id}/exceptions", response_model=ShopHoursExceptionOut, status_code=status.HTTP_201_CREATED)
async def add_shop_exception(
    shop_id: int,
    obj_in: ShopHoursExceptionCreate,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BusinessService = Depends(get_business_service)
):
    """Add a holiday or temporary closure exception."""
    return await service.add_shop_exception(
        shop_id=shop_id,
        obj_in=obj_in,
        user_id=int(token_payload["user_id"]),
        user_role=token_payload["role"]
    )

# ==========================================
# Promotions
# ==========================================

@router.get("/shops/{shop_id}/promotions/active", response_model=List[PromotionOut])
async def get_active_promotions(
    shop_id: int,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BusinessService = Depends(get_business_service)
):
    """Fetch currently active promotions (start_time <= now <= end_time)."""
    return await service.get_active_promotions(
        shop_id=shop_id,
        user_id=int(token_payload["user_id"]),
        user_role=token_payload["role"]
    )

@router.post("/shops/{shop_id}/promotions", response_model=PromotionOut, status_code=status.HTTP_201_CREATED)
async def create_promotion(
    shop_id: int,
    obj_in: PromotionCreate,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BusinessService = Depends(get_business_service)
):
    """Schedule a new promotion for the shop."""
    return await service.create_promotion(
        shop_id=shop_id,
        obj_in=obj_in,
        user_id=int(token_payload["user_id"]),
        user_role=token_payload["role"]
    )

# ==========================================
# RBAC
# ==========================================

@router.post("/shops/{shop_id}/staff", response_model=ShopStaffOut, status_code=status.HTTP_201_CREATED)
async def add_shop_staff(
    shop_id: int,
    staff_in: ShopStaffAdd,
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: BusinessService = Depends(get_business_service)
):
    """Grant a user management privileges over this shop via email."""
    return await service.add_staff(
        shop_id=shop_id,
        staff_in=staff_in,
        current_user_id=int(token_payload["user_id"]),
        current_user_role=token_payload["role"]
    )