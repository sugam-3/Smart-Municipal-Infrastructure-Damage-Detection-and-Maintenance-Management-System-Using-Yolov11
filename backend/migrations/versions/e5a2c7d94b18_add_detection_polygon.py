"""add the outline (polygon) of a detection

Revision ID: e5a2c7d94b18
Revises: d3e8b6a41c97
Create Date: 2026-12-20 11:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'e5a2c7d94b18'
down_revision = 'd3e8b6a41c97'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('detections') as batch:
        batch.add_column(sa.Column('polygon_json', sa.JSON(), nullable=True))


def downgrade():
    with op.batch_alter_table('detections') as batch:
        batch.drop_column('polygon_json')
