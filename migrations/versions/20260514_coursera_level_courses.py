"""coursera level course metadata

Revision ID: 20260514_coursera_courses
Revises: 20260511_courses_learning
Create Date: 2026-05-14
"""
from alembic import op
import sqlalchemy as sa


revision = "20260514_coursera_courses"
down_revision = "20260511_courses_learning"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("courses", sa.Column("subtitle", sa.String(length=260), nullable=False, server_default=""))
    op.add_column("courses", sa.Column("level", sa.String(length=80), nullable=False, server_default=""))
    op.add_column("courses", sa.Column("language", sa.String(length=80), nullable=False, server_default="English"))
    op.add_column("courses", sa.Column("instructor_name", sa.String(length=160), nullable=False, server_default=""))
    op.add_column("courses", sa.Column("estimated_minutes", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("courses", sa.Column("skills_json", sa.Text(), nullable=False, server_default="[]"))
    op.add_column("courses", sa.Column("learning_objectives_json", sa.Text(), nullable=False, server_default="[]"))
    op.add_column("courses", sa.Column("certificate_enabled", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("courses", sa.Column("badge_enabled", sa.Boolean(), nullable=False, server_default=sa.true()))

    op.add_column("course_chapters", sa.Column("description", sa.Text(), nullable=False, server_default=""))
    op.add_column("course_chapters", sa.Column("estimated_minutes", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("course_chapters", sa.Column("learning_objectives_json", sa.Text(), nullable=False, server_default="[]"))

    op.add_column("course_sections", sa.Column("description", sa.Text(), nullable=False, server_default=""))
    op.add_column("course_sections", sa.Column("estimated_minutes", sa.Integer(), nullable=False, server_default="0"))

    op.add_column("course_blocks", sa.Column("description", sa.Text(), nullable=False, server_default=""))
    op.add_column("course_blocks", sa.Column("estimated_minutes", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("course_blocks", sa.Column("alt_text", sa.Text(), nullable=False, server_default=""))
    op.add_column("course_blocks", sa.Column("transcript", sa.Text(), nullable=False, server_default=""))
    op.add_column("course_blocks", sa.Column("source_label", sa.String(length=220), nullable=False, server_default=""))
    op.add_column("course_blocks", sa.Column("rubric_json", sa.Text(), nullable=False, server_default="{}"))
    op.add_column("course_blocks", sa.Column("completion_rule", sa.String(length=40), nullable=False, server_default="manual"))
    block_columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("course_blocks")}
    if "strict_media" not in block_columns:
        op.add_column("course_blocks", sa.Column("strict_media", sa.Boolean(), nullable=False, server_default=sa.false()))

    op.add_column("course_progress", sa.Column("enrollment_source", sa.String(length=40), nullable=False, server_default="self"))
    op.add_column("course_progress", sa.Column("assignment_id", sa.Integer(), sa.ForeignKey("learning_assignments.id"), nullable=True))
    op.add_column("course_progress", sa.Column("deadline_at", sa.DateTime(), nullable=True))
    op.add_column("course_progress", sa.Column("last_activity_at", sa.DateTime(), nullable=True))
    op.add_column("course_progress", sa.Column("badge_awarded_at", sa.DateTime(), nullable=True))
    op.add_column("course_progress", sa.Column("certificate_awarded_at", sa.DateTime(), nullable=True))

    op.add_column("awards", sa.Column("course_id", sa.Integer(), sa.ForeignKey("courses.id"), nullable=True))
    op.create_index("ix_course_progress_assignment_id", "course_progress", ["assignment_id"])
    op.create_index("ix_awards_course_id", "awards", ["course_id"])
    op.alter_column("awards", "attempt_id", nullable=True)
    op.alter_column("awards", "test_config_id", nullable=True)


def downgrade() -> None:
    op.drop_index("ix_awards_course_id", table_name="awards")
    op.drop_index("ix_course_progress_assignment_id", table_name="course_progress")
    op.alter_column("awards", "test_config_id", nullable=False)
    op.alter_column("awards", "attempt_id", nullable=False)
    op.drop_column("awards", "course_id")
    for column in ["certificate_awarded_at", "badge_awarded_at", "last_activity_at", "deadline_at", "assignment_id", "enrollment_source"]:
        op.drop_column("course_progress", column)
    for column in ["completion_rule", "rubric_json", "source_label", "transcript", "alt_text", "estimated_minutes", "description"]:
        op.drop_column("course_blocks", column)
    for column in ["estimated_minutes", "description"]:
        op.drop_column("course_sections", column)
    for column in ["learning_objectives_json", "estimated_minutes", "description"]:
        op.drop_column("course_chapters", column)
    for column in [
        "badge_enabled",
        "certificate_enabled",
        "learning_objectives_json",
        "skills_json",
        "estimated_minutes",
        "instructor_name",
        "language",
        "level",
        "subtitle",
    ]:
        op.drop_column("courses", column)
