from datetime import datetime
from sqlalchemy import String, Integer, DateTime, ForeignKey, Index, UniqueConstraint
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