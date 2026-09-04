from typing import Any
from sqlalchemy import String, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from geoalchemy2 import Geometry

from src.database.base import Base


class Building(Base):
    __tablename__ = "buildings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    
    boundary_geom: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POLYGON", srid=4326),
        nullable=True,
        comment="Polygon, SRID 4326 — property footprint for geofencing"
    )
    
    is_public: Mapped[bool] = mapped_column(
        Boolean, 
        default=True, 
        server_default="true",
        nullable=False,
        comment="Determines global view access"
    )

class BuildingAccess(Base):
    __tablename__ = "building_access"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    building_id: Mapped[int] = mapped_column(
        ForeignKey("buildings.id", ondelete="CASCADE"), 
        nullable=False
    )
    
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        comment="FK to users table (Identity Layer)"
    )
    
    role: Mapped[str] = mapped_column(
        String, 
        nullable=False, 
        comment="admin, editor, viewer (for private buildings)"
    )

class AccessPoint(Base):
    __tablename__ = "access_points"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    building_id: Mapped[int] = mapped_column(
        ForeignKey("buildings.id", ondelete="CASCADE"), 
        nullable=False
    )
    
    name: Mapped[str] = mapped_column(
        String, 
        nullable=False, 
        comment="e.g., Main Lobby, South Exit, Fire Escape"
    )
    
    is_entrance: Mapped[bool] = mapped_column(
        Boolean, 
        default=True, 
        server_default="true"
    )
    
    is_exit: Mapped[bool] = mapped_column(
        Boolean, 
        default=True, 
        server_default="true", 
        comment="False for entrance-only gates; True for bidirectional"
    )
    
    geom: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326),
        nullable=False,
        comment="Point, SRID 4326 — real-world GPS location"
    )
    
    node_id: Mapped[int] = mapped_column(
        ForeignKey("nodes.id", ondelete="CASCADE"),
        nullable=False,
        comment="The indoor graph node this door connects to"
    )