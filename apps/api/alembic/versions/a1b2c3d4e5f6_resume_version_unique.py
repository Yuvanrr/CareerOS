"""resume version uniqueness

Revision ID: a1b2c3d4e5f6
Revises: 43f32a7aac25
Create Date: 2026-12-31 00:00:00.000000

"""
from alembic import op


revision = 'a1b2c3d4e5f6'
down_revision = '43f32a7aac25'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('resume_versions', schema=None) as batch_op:
        batch_op.create_unique_constraint('uq_resume_versions_resume_number', ['resume_id', 'version_number'])


def downgrade() -> None:
    with op.batch_alter_table('resume_versions', schema=None) as batch_op:
        batch_op.drop_constraint('uq_resume_versions_resume_number', type_='unique')
