"""public profile settings

Revision ID: 20260511_public_profiles
Revises: 20260511_platform_upgrade
Create Date: 2026-05-11
"""
from alembic import op
import sqlalchemy as sa


revision = "20260511_public_profiles"
down_revision = "20260511_platform_upgrade"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("profile_public", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("users", sa.Column("profile_picture_url", sa.String(length=500), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "profile_picture_url")
    op.drop_column("users", "profile_public")
