"""add the engineer's summary to inspections

Revision ID: c7a92e4d1f58
Revises: b41d5e8c3a72
Create Date: 2026-12-20 08:30:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'c7a92e4d1f58'
down_revision = 'b41d5e8c3a72'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('inspections') as batch:
        batch.add_column(sa.Column('summary_text', sa.Text(), nullable=True))
        batch.add_column(sa.Column('summary_ai_assisted', sa.Boolean(), server_default='0', nullable=False))
        batch.add_column(sa.Column('summary_by', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('summary_at', sa.DateTime(), nullable=True))
        batch.create_foreign_key(op.f('fk_inspections_summary_by_users'), 'users', ['summary_by'], ['id'])


def downgrade():
    with op.batch_alter_table('inspections') as batch:
        batch.drop_constraint(op.f('fk_inspections_summary_by_users'), type_='foreignkey')
        batch.drop_column('summary_at')
        batch.drop_column('summary_by')
        batch.drop_column('summary_ai_assisted')
        batch.drop_column('summary_text')
