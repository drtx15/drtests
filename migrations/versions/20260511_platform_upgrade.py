"""platform upgrade baseline

Revision ID: 20260511_platform_upgrade
Revises:
Create Date: 2026-05-11
"""
from alembic import op
import sqlalchemy as sa


revision = "20260511_platform_upgrade"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("show_public_awards", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("test_configs", sa.Column("status", sa.String(length=20), nullable=False, server_default="active"))
    op.add_column("test_configs", sa.Column("published_version_id", sa.Integer(), nullable=True))
    op.add_column("test_configs", sa.Column("review_show_section_breakdown", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("test_configs", sa.Column("review_show_wrong_answers", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("test_configs", sa.Column("review_show_correct_answers", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("test_configs", sa.Column("review_show_open_answers", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("test_configs", sa.Column("review_show_time_spent", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("test_configs", sa.Column("certificate_enabled", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("test_configs", sa.Column("badge_enabled", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("test_configs", sa.Column("badge_threshold_percent", sa.Float(), nullable=False, server_default="90.0"))
    op.add_column("test_configs", sa.Column("badge_asset", sa.Text(), nullable=True))
    op.add_column("test_configs", sa.Column("updated_at", sa.DateTime(), nullable=True))
    op.add_column("questions", sa.Column("current_version_id", sa.Integer(), nullable=True))
    op.add_column("questions", sa.Column("created_at", sa.DateTime(), nullable=True))
    op.add_column("questions", sa.Column("updated_at", sa.DateTime(), nullable=True))
    op.add_column("attempts", sa.Column("test_version_id", sa.Integer(), nullable=True))
    op.add_column("attempts", sa.Column("assignment_id", sa.Integer(), nullable=True))
    op.add_column("attempts", sa.Column("legacy_summary_only", sa.Boolean(), nullable=False, server_default=sa.false()))

    op.create_table(
        "test_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("test_config_id", sa.Integer(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="draft"),
        sa.Column("topic_name", sa.String(length=120), nullable=False),
        sa.Column("level_name", sa.String(length=120), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=False, server_default="900"),
        sa.Column("passing_percent", sa.Float(), nullable=False, server_default="60.0"),
        sa.Column("questions_per_attempt", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("shuffle_options", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("max_cheat_violations", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("review_show_section_breakdown", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("review_show_wrong_answers", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("review_show_correct_answers", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("review_show_open_answers", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("review_show_time_spent", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("certificate_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("badge_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("badge_threshold_percent", sa.Float(), nullable=False, server_default="90.0"),
        sa.Column("badge_asset", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("published_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "question_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("test_config_id", sa.Integer(), nullable=False),
        sa.Column("section_id", sa.Integer(), nullable=True),
        sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("options_json", sa.Text(), nullable=False),
        sa.Column("correct_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("question_type", sa.String(length=30), nullable=False, server_default="one_answer"),
        sa.Column("points", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "test_version_questions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("test_version_id", sa.Integer(), nullable=False),
        sa.Column("question_version_id", sa.Integer(), nullable=False),
        sa.Column("source_question_id", sa.Integer(), nullable=False),
        sa.Column("source_section_id", sa.Integer(), nullable=True),
        sa.Column("section_title", sa.String(length=160), nullable=False, server_default="Main Section"),
        sa.Column("section_position", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("section_questions_per_attempt", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("section_shuffle_questions", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_table(
        "attempt_answers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("attempt_id", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.Integer(), nullable=True),
        sa.Column("question_version_id", sa.Integer(), nullable=True),
        sa.Column("test_version_question_id", sa.Integer(), nullable=True),
        sa.Column("section_id", sa.Integer(), nullable=True),
        sa.Column("section_title", sa.String(length=160), nullable=False, server_default="Main Section"),
        sa.Column("section_position", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("question_type", sa.String(length=30), nullable=False, server_default="one_answer"),
        sa.Column("selected_answer_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("correct_answer_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("open_answer_text", sa.Text(), nullable=True),
        sa.Column("is_correct", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("awarded_points", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_points", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("time_spent_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_table("groups", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(length=160), nullable=False), sa.Column("description", sa.Text(), nullable=False, server_default=""), sa.Column("created_at", sa.DateTime(), nullable=True))
    op.create_table("group_memberships", sa.Column("group_id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), primary_key=True), sa.Column("created_at", sa.DateTime(), nullable=True))
    op.create_table("assignments", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("test_config_id", sa.Integer(), nullable=False), sa.Column("test_version_id", sa.Integer(), nullable=True), sa.Column("title", sa.String(length=200), nullable=False), sa.Column("deadline_at", sa.DateTime(), nullable=True), sa.Column("attempts_allowed", sa.Integer(), nullable=False, server_default="1"), sa.Column("required", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("pass_required", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("consume_credits", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(), nullable=True))
    op.create_table("assignment_recipients", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("assignment_id", sa.Integer(), nullable=False), sa.Column("recipient_type", sa.String(length=20), nullable=False, server_default="user"), sa.Column("recipient_id", sa.Integer(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=True))
    op.create_table("awards", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), nullable=False), sa.Column("attempt_id", sa.Integer(), nullable=False), sa.Column("test_config_id", sa.Integer(), nullable=False), sa.Column("test_version_id", sa.Integer(), nullable=True), sa.Column("award_type", sa.String(length=30), nullable=False, server_default="badge"), sa.Column("title", sa.String(length=220), nullable=False), sa.Column("public_visible", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("asset_svg", sa.Text(), nullable=True), sa.Column("issued_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    for table_name in ["awards", "assignment_recipients", "assignments", "group_memberships", "groups", "attempt_answers", "test_version_questions", "question_versions", "test_versions"]:
        op.drop_table(table_name)
