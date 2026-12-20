"""add repair photo location and repair verification result

Revision ID: d3e8b6a41c97
Revises: c7a92e4d1f58
Create Date: 2026-12-20 09:30:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'd3e8b6a41c97'
down_revision = 'c7a92e4d1f58'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('images') as batch:
        batch.add_column(sa.Column('latitude', sa.Numeric(precision=9, scale=6), nullable=True))
        batch.add_column(sa.Column('longitude', sa.Numeric(precision=9, scale=6), nullable=True))
        batch.add_column(sa.Column('gps_accuracy_m', sa.Numeric(precision=8, scale=2), nullable=True))
        batch.create_check_constraint(
            op.f('ck_images_photo_location_valid'),
            "(latitude IS NULL) = (longitude IS NULL)"
            " AND (latitude IS NULL OR (latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180))",
        )
    with op.batch_alter_table('maintenance_tasks') as batch:
        batch.add_column(sa.Column('verification_outcome', sa.String(length=15), nullable=True))
        batch.add_column(sa.Column('verification_json', sa.JSON(), nullable=True))
        batch.add_column(sa.Column('verified_at', sa.DateTime(), nullable=True))
        batch.create_check_constraint(
            op.f('ck_maintenance_tasks_verification_outcome_valid'),
            "verification_outcome IS NULL OR verification_outcome IN ('verified', 'flagged', 'needs_review')",
        )


def downgrade():
    with op.batch_alter_table('maintenance_tasks') as batch:
        batch.drop_constraint(op.f('ck_maintenance_tasks_verification_outcome_valid'), type_='check')
        batch.drop_column('verified_at')
        batch.drop_column('verification_json')
        batch.drop_column('verification_outcome')
    with op.batch_alter_table('images') as batch:
        batch.drop_constraint(op.f('ck_images_photo_location_valid'), type_='check')
        batch.drop_column('gps_accuracy_m')
        batch.drop_column('longitude')
        batch.drop_column('latitude')
