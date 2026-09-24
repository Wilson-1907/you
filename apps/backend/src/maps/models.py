from sqlalchemy import String, Boolean, Float, Integer, ForeignKey, Index, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from typing import Any
from geoalchemy2 import Geometry

from src.database.base import Base


class Floor(Base):
    __tablename__ = "floors"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    building_id: Mapped[int] = mapped_column(
        ForeignKey("buildings.id", ondelete="CASCADE"), 
        nullable=False
    )
    
    floor_index: Mapped[float] = mapped_column(
        Float, 
        nullable=False, 
        comment="For vertical routing/sorting: -1.0, 0.0, 0.5, 1.0"
    )
    
    floor_name: Mapped[str] = mapped_column(
        String, 
        nullable=False, 
        comment="For UI: B2, Lower Ground, Ground, Mezzanine"
    )
    
    is_default: Mapped[bool] = mapped_column(
        Boolean, 
        default=False, 
        server_default="false",
        comment="Which floor to show when app first loads"
    )
    
    # The UI Data
    image_url: Mapped[str | None] = mapped_column(String, nullable=True)
    image_width: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="In pixels")
    image_height: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="In pixels")
    
    # Affine transform parameters for future image updates/re-exports
    offset_x: Mapped[int] = mapped_column(Integer, default=0, server_default="0", comment="Additive translation correction")
    offset_y: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    scale_x: Mapped[float] = mapped_column(Float, default=1.0, server_default="1.0", comment="Multiplicative correction")
    scale_y: Mapped[float] = mapped_column(Float, default=1.0, server_default="1.0")
    
    # The AI / BLE Rosetta Stone
    scale_ppm: Mapped[float] = mapped_column(
        Float, 
        nullable=False, 
        comment="Pixels Per Meter. Translates physical reality to UI pixels."
    )

    # The Geographic Calibration
    gps_calibration: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="3-pin affine calibration { image: {w,h}, anchors: { topLeft, ... } }"
    )

    __table_args__ = (
        # Postgres partial unique index: only one default floor allowed per building
        Index(
            "one_default_per_building",
            "building_id",
            postgresql_where=(is_default == True),
            unique=True
        ),
    )

class Node(Base):
    __tablename__ = "nodes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    floor_id: Mapped[int] = mapped_column(
        ForeignKey("floors.id", ondelete="CASCADE"), 
        nullable=False
    )
    
    # SRID 0 means these are raw pixel coordinates (x, y) on the floorplan image
    geom: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POINT", srid=0),
        nullable=False,
        comment="SRID 0 - Literal pixel coordinates on this specific floor image"
    )
    
    # The UI / Text Label
    label: Mapped[str | None] = mapped_column(
        String, 
        nullable=True, 
        comment="Human-readable text for non-shop nodes (e.g., Men's Restroom, Exit A)"
    )
    
    node_type: Mapped[str] = mapped_column(String, nullable=False)
    access_level: Mapped[str] = mapped_column(
        String, 
        default="public", 
        server_default="public", 
        nullable=False
    )
    
    # Booleans
    is_active: Mapped[bool] = mapped_column(
        Boolean, 
        default=True, 
        server_default="true", 
        comment="Toggle false if a node is temporarily closed"
    )
    is_accessible: Mapped[bool] = mapped_column(
        Boolean, 
        default=True, 
        server_default="true", 
        comment="False for revolving doors, turnstiles, tight gates"
    )
    
    # Grouping for stairs/elevators
    transition_group: Mapped[str | None] = mapped_column(
        String, 
        nullable=True, 
        comment='e.g., "Elevator Bank A" - groups vertical nodes together for UI text'
    )

    # Database-level typo safety
    __table_args__ = (
        CheckConstraint(
            "node_type IN ('destination', 'intersection', 'transition', 'waypoint')",
            name="chk_nodes_type"
        ),
        CheckConstraint(
            "access_level IN ('public', 'staff', 'post_security', 'guest')",
            name="chk_nodes_access_level"
        ),
    )

class Edge(Base):
    __tablename__ = "edges"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # The two dots being connected
    source_node_id: Mapped[int] = mapped_column(
        ForeignKey("nodes.id", ondelete="CASCADE"), 
        nullable=False
    )
    target_node_id: Mapped[int] = mapped_column(
        ForeignKey("nodes.id", ondelete="CASCADE"), 
        nullable=False
    )
    
    # pgRouting needs a mathematical cost. 
    # Usually this is the physical length calculated using the floor's scale_ppm
    weight: Mapped[float] = mapped_column(
        Float, 
        nullable=False,
        comment="Distance/cost for the pgRouting algorithm"
    )
    
    path_type: Mapped[str] = mapped_column(
        String, 
        nullable=False,
        comment="flat, stairs, elevator, escalator, ramp"
    )
    
    is_accessible: Mapped[bool] = mapped_column(
        Boolean, 
        default=True, 
        server_default="true",
        comment="Filters out stairs/escalators during wheelchair/stroller routing"
    )
    
    __table_args__ = (
        CheckConstraint(
            "path_type IN ('flat', 'stairs', 'elevator', 'escalator', 'ramp')",
            name="chk_edges_path_type"
        ),
    )