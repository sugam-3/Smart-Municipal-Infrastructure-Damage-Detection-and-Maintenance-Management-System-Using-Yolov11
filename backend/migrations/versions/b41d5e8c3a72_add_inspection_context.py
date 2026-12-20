"""add OpenStreetMap context to inspections

Revision ID: b41d5e8c3a72
Revises: 8f2c1a7d9b10
Create Date: 2026-12-19 19:30:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'b41d5e8c3a72'
down_revision = '8f2c1a7d9b10'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('inspections') as batch:
        batch.add_column(sa.Column('context_json', sa.JSON(), nullable=True))
        batch.add_column(sa.Column('context_fetched_at', sa.DateTime(), nullable=True))


def downgrade():
    with op.batch_alter_table('inspections') as batch:
        batch.drop_column('context_fetched_at')
        batch.drop_column('context_json')
