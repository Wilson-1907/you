from sqlalchemy import String, Boolean, Float, Integer, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column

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

    __table_args__ = (
        # Postgres partial unique index: only one default floor allowed per building
        Index(
            "one_default_per_building",
            "building_id",
            postgresql_where=(is_default == True),
            unique=True
        ),
    )