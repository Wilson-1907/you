from typing import Any
from sqlalchemy import String, Boolean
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