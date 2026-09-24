"""add gps_calibration to floors

Revision ID: 7cec227a3dca
Revises: 0dfb198e8765
Create Date: 2026-09-24 11:41:56.548755

"""
from typing import Sequence, Union

from alembic import op
import geoalchemy2
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '7cec227a3dca'
down_revision: Union[str, Sequence[str], None] = '0dfb198e8765'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('floors', sa.Column('gps_calibration', postgresql.JSONB(astext_type=sa.Text()), nullable=True, comment='3-pin affine calibration { image: {w,h}, anchors: { topLeft, ... } }'))
    op.alter_column('nodes', 'geom',
               existing_type=geoalchemy2.types.Geometry(geometry_type='POINT', dimension=2, from_text='ST_GeomFromEWKT', name='geometry', nullable=False, _spatial_index_reflected=True),
               type_=geoalchemy2.types.Geometry(geometry_type='POINT', srid=0, dimension=2, from_text='ST_GeomFromEWKT', name='geometry', nullable=False),
               existing_comment='SRID 0 - Literal pixel coordinates on this specific floor image',
               existing_nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column('nodes', 'geom',
               existing_type=geoalchemy2.types.Geometry(geometry_type='POINT', srid=0, dimension=2, from_text='ST_GeomFromEWKT', name='geometry', nullable=False),
               type_=geoalchemy2.types.Geometry(geometry_type='POINT', dimension=2, from_text='ST_GeomFromEWKT', name='geometry', nullable=False, _spatial_index_reflected=True),
               existing_comment='SRID 0 - Literal pixel coordinates on this specific floor image',
               existing_nullable=False)
    op.drop_column('floors', 'gps_calibration')