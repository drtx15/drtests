"""courses and learning ecosystem

Revision ID: 20260511_courses_learning
Revises: 20260511_public_profiles
Create Date: 2026-05-11
"""
from alembic import op
import sqlalchemy as sa


revision = "20260511_courses_learning"
down_revision = "20260511_public_profiles"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("test_configs", sa.Column("assessment_visibility", sa.String(length=30), nullable=False, server_default="public"))
    op.add_column("test_versions", sa.Column("assessment_visibility", sa.String(length=30), nullable=False, server_default="public"))

    op.create_table(
        "assets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_user_id", sa.Integer(), nullable=True),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("object_key", sa.String(length=600), nullable=False, unique=True),
        sa.Column("content_type", sa.String(length=120), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("storage_backend", sa.String(length=30), nullable=False, server_default="local"),
        sa.Column("public_url", sa.String(length=800), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "courses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("slug", sa.String(length=240), nullable=False, unique=True),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="draft"),
        sa.Column("visibility", sa.String(length=30), nullable=False, server_default="private"),
        sa.Column("cover_asset_id", sa.Integer(), nullable=True),
        sa.Column("cover_url", sa.String(length=800), nullable=True),
        sa.Column("xp_reward", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("completion_badge_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("strict_media", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("max_media_violations", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.Column("published_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "course_chapters",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "course_sections",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("chapter_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "course_blocks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("section_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("block_type", sa.String(length=30), nullable=False, server_default="rich_text"),
        sa.Column("position", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("required", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("content_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("asset_id", sa.Integer(), nullable=True),
        sa.Column("external_url", sa.String(length=1000), nullable=True),
        sa.Column("test_config_id", sa.Integer(), nullable=True),
        sa.Column("gate_type", sa.String(length=30), nullable=False, server_default="none"),
        sa.Column("completion_threshold_percent", sa.Integer(), nullable=False, server_default="95"),
        sa.Column("strict_media", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("max_media_violations", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("xp_reward", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "course_progress",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="in_progress"),
        sa.Column("percent_complete", sa.Float(), nullable=False, server_default="0"),
        sa.Column("xp_awarded", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "course_block_progress",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("block_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="in_progress"),
        sa.Column("progress_percent", sa.Float(), nullable=False, server_default="0"),
        sa.Column("media_position_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("media_duration_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("violations", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("attempt_id", sa.Integer(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "learning_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=True),
        sa.Column("block_id", sa.Integer(), nullable=True),
        sa.Column("test_config_id", sa.Integer(), nullable=True),
        sa.Column("attempt_id", sa.Integer(), nullable=True),
        sa.Column("event_type", sa.String(length=60), nullable=False),
        sa.Column("xp", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("unique_key", sa.String(length=300), nullable=True, unique=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "learning_assignments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("target_type", sa.String(length=30), nullable=False, server_default="course"),
        sa.Column("course_id", sa.Integer(), nullable=True),
        sa.Column("test_config_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("deadline_at", sa.DateTime(), nullable=True),
        sa.Column("required", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("pass_required", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("consume_credits", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "learning_assignment_recipients",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("assignment_id", sa.Integer(), nullable=False),
        sa.Column("recipient_type", sa.String(length=20), nullable=False, server_default="user"),
        sa.Column("recipient_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    for table_name in [
        "learning_assignment_recipients",
        "learning_assignments",
        "learning_events",
        "course_block_progress",
        "course_progress",
        "course_blocks",
        "course_sections",
        "course_chapters",
        "courses",
        "assets",
    ]:
        op.drop_table(table_name)
    op.drop_column("test_versions", "assessment_visibility")
    op.drop_column("test_configs", "assessment_visibility")
