from datetime import datetime, time, date 
from sqlalchemy import String, Integer, DateTime, ForeignKey, Index, UniqueConstraint, Time, Date, Text, CheckConstraint, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import Vector

from src.database.base import Base


class Shop(Base):
    __tablename__ = "shops"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Cross-module Spatial Links
    building_id: Mapped[int] = mapped_column(
        ForeignKey("buildings.id", ondelete="CASCADE"), 
        nullable=False,
        comment="Denormalized for read speed"
    )
    node_id: Mapped[int] = mapped_column(
        ForeignKey("nodes.id", ondelete="RESTRICT"), 
        nullable=False,
        comment="The primary physical routing destination"
    )
    
    # Business Data
    name: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[str | None] = mapped_column(String, nullable=True, comment="e.g., Electronics, Cafe")
    
    # UI Display Data
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String, nullable=True)
    
    # The AI Search Engine
    search_embedding = mapped_column(
        Vector(768), # 768 is a standard dimension size for many modern LLMs
        nullable=True,
        comment="pgvector column. Nullable to support free keyword search initially."
    )
    
    # Auditing (Delegated to Postgres triggers!)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(),
        comment="Updated via Postgres BEFORE UPDATE trigger"
    )

    __table_args__ = (
        Index("ix_shops_building_id", "building_id"),
        Index("ix_shops_node_id", "node_id"),
    )


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(
        String, 
        unique=True, 
        nullable=False, 
        comment="e.g., coffee, sneakers, gift, vegan"
    )
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ShopTag(Base):
    __tablename__ = "shop_tags"

    # We use a composite primary key here for the junction table
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"), 
        primary_key=True
    )
    tag_id: Mapped[int] = mapped_column(
        ForeignKey("tags.id", ondelete="CASCADE"), 
        primary_key=True
    )

    __table_args__ = (
        # Note: Composite PK automatically creates a unique constraint for the combination,
        # but we explicitly index tag_id to speed up standard keyword searches.
        Index("ix_shop_tags_tag_id", "tag_id"),
    )

class ShopHour(Base):
    __tablename__ = "shop_hours"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"), 
        nullable=False
    )
    
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False, comment="0 = Sunday, 1 = Monday, etc.")
    open_time: Mapped[time] = mapped_column(Time, nullable=False)
    close_time: Mapped[time] = mapped_column(Time, nullable=False)

    __table_args__ = (
        UniqueConstraint("shop_id", "day_of_week", name="uq_shop_hours_day"),
    )


class ShopHoursException(Base):
    __tablename__ = "shop_hours_exceptions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"), 
        nullable=False
    )
    
    exception_date: Mapped[date] = mapped_column(Date, nullable=False)
    
    is_closed: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    open_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    close_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(),
        comment="Updated via Postgres BEFORE UPDATE trigger"
    )

    __table_args__ = (
        UniqueConstraint("shop_id", "exception_date", name="uq_shop_exceptions_date"),
        # The cross-column data integrity constraint we talked about
        CheckConstraint(
            "(is_closed = true AND open_time IS NULL AND close_time IS NULL) OR "
            "(is_closed = false AND open_time IS NOT NULL AND close_time IS NOT NULL)",
            name="chk_shop_exceptions_consistency"
        ),
    )


class ShopAccess(Base):
    __tablename__ = "shop_access"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"), 
        nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), 
        nullable=False
    )
    
    role: Mapped[str] = mapped_column(String, nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint("role IN ('owner', 'manager', 'staff')", name="chk_shop_access_role"),
        UniqueConstraint("shop_id", "user_id", name="uq_shop_access_user"),
        Index("ix_shop_access_user_id", "user_id"), # For "Show me my shops" queries
    )


class Promotion(Base):
    __tablename__ = "promotions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"), 
        nullable=False
    )
    
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String, nullable=True)
    
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(),
        comment="Updated via Postgres BEFORE UPDATE trigger"
    )

    __table_args__ = (
        CheckConstraint("end_time > start_time", name="chk_promotions_time_range"),
        Index("ix_promotions_shop_id", "shop_id"),
    )