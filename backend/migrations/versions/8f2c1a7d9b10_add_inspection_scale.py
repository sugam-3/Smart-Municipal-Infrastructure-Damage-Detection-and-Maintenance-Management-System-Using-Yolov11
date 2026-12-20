"""add inspection scale (calibration) for measuring in millimetres

Revision ID: 8f2c1a7d9b10
Revises: 6248e6ae8389
Create Date: 2026-12-19 14:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = '8f2c1a7d9b10'
down_revision = '6248e6ae8389'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('inspections') as batch:
        batch.add_column(sa.Column('calibration_x1', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('calibration_y1', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('calibration_x2', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('calibration_y2', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('calibration_length_mm', sa.Numeric(precision=8, scale=1), nullable=True))
        batch.add_column(sa.Column('calibration_by', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('calibration_at', sa.DateTime(), nullable=True))
        batch.create_foreign_key(op.f('fk_inspections_calibration_by_users'), 'users', ['calibration_by'], ['id'])
        batch.create_check_constraint(
            op.f('ck_inspections_calibration_complete'),
            "(calibration_x1 IS NULL) = (calibration_y1 IS NULL)"
            " AND (calibration_x1 IS NULL) = (calibration_x2 IS NULL)"
            " AND (calibration_x1 IS NULL) = (calibration_y2 IS NULL)"
            " AND (calibration_x1 IS NULL) = (calibration_length_mm IS NULL)"
            " AND (calibration_x1 IS NULL) = (calibration_by IS NULL)"
            " AND (calibration_x1 IS NULL) = (calibration_at IS NULL)",
        )
        batch.create_check_constraint(
            op.f('ck_inspections_calibration_length_positive'),
            "calibration_length_mm IS NULL OR calibration_length_mm > 0",
        )


def downgrade():
    with op.batch_alter_table('inspections') as batch:
        batch.drop_constraint(op.f('ck_inspections_calibration_length_positive'), type_='check')
        batch.drop_constraint(op.f('ck_inspections_calibration_complete'), type_='check')
        batch.drop_constraint(op.f('fk_inspections_calibration_by_users'), type_='foreignkey')
        batch.drop_column('calibration_at')
        batch.drop_column('calibration_by')
        batch.drop_column('calibration_length_mm')
        batch.drop_column('calibration_y2')
        batch.drop_column('calibration_x2')
        batch.drop_column('calibration_y1')
        batch.drop_column('calibration_x1')
