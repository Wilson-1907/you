from typing import Optional, List
from datetime import datetime, time, date
from pydantic import BaseModel, ConfigDict, Field, EmailStr, model_validator

# ==========================================
# 1. Tags
# ==========================================

class TagBase(BaseModel):
    name: str = Field(..., examples=["coffee", "sneakers", "vegan"])

class TagCreate(TagBase):
    pass

class TagOut(TagBase):
    id: int
    
    model_config = ConfigDict(from_attributes=True)

# ==========================================
# 2. Shops
# ==========================================

class ShopBase(BaseModel):
    name: str = Field(..., examples=["ArtCaffe", "Nike Store"])
    category: Optional[str] = Field(default=None, examples=["Cafe", "Apparel"])
    description: Optional[str] = None
    logo_url: Optional[str] = None

class ShopCreate(ShopBase):
    # node_id is required so we know exactly where it sits on the map,
    # but building_id is extracted from the URL path.
    node_id: int

class ShopUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None
    node_id: Optional[int] = None

class ShopOut(ShopBase):
    id: int
    building_id: int
    node_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# ==========================================
# 3. Business Hours & Exceptions
# ==========================================

class ShopHourBase(BaseModel):
    day_of_week: int = Field(..., ge=0, le=6, description="0 = Sunday, 1 = Monday, etc.")
    open_time: time
    close_time: time

class ShopHourCreate(ShopHourBase):
    pass

class ShopHourOut(ShopHourBase):
    id: int
    shop_id: int

    model_config = ConfigDict(from_attributes=True)

class ShopHoursExceptionBase(BaseModel):
    exception_date: date
    is_closed: bool = False
    open_time: Optional[time] = None
    close_time: Optional[time] = None

class ShopHoursExceptionCreate(ShopHoursExceptionBase):
    @model_validator(mode="after")
    def check_time_consistency(self) -> 'ShopHoursExceptionCreate':
        if self.is_closed:
            if self.open_time is not None or self.close_time is not None:
                raise ValueError("If is_closed is true, open_time and close_time must be null.")
        else:
            if self.open_time is None or self.close_time is None:
                raise ValueError("If is_closed is false, both open_time and close_time must be provided.")
        return self

class ShopHoursExceptionOut(ShopHoursExceptionBase):
    id: int
    shop_id: int
    
    model_config = ConfigDict(from_attributes=True)

# ==========================================
# 4. Promotions
# ==========================================

class PromotionBase(BaseModel):
    title: str = Field(..., examples=["50% Off Selected Shoes", "Buy 1 Get 1 Free"])
    description: Optional[str] = None
    image_url: Optional[str] = None
    start_time: datetime
    end_time: datetime
    is_active: bool = True

class PromotionCreate(PromotionBase):
    @model_validator(mode="after")
    def check_time_range(self) -> 'PromotionCreate':
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be strictly greater than start_time.")
        return self

class PromotionOut(PromotionBase):
    id: int
    shop_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# ==========================================
# 5. Access Control (RBAC)
# ==========================================

class ShopStaffAdd(BaseModel):
    email: EmailStr
    role: str = Field(..., pattern="^(owner|manager|staff)$")

class ShopStaffOut(BaseModel):
    id: int
    shop_id: int
    user_id: int
    role: str
    
    model_config = ConfigDict(from_attributes=True)