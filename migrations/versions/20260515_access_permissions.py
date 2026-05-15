"""access based permissions

Revision ID: 20260515_access_permissions
Revises: 20260514_coursera_courses
Create Date: 2026-05-15
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260515_access_permissions"
down_revision = "20260514_coursera_courses"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "access_grants",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("permission", sa.String(length=80), nullable=False),
        sa.Column("scope_type", sa.String(length=30), nullable=False, server_default="site"),
        sa.Column("scope_id", sa.Integer(), nullable=True),
        sa.Column("granted_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_access_grants_user_id", "access_grants", ["user_id"])
    op.create_index("ix_access_grants_permission", "access_grants", ["permission"])
    op.create_index("ix_access_grants_scope_type", "access_grants", ["scope_type"])
    op.create_index("ix_access_grants_scope_id", "access_grants", ["scope_id"])
    op.create_index("ix_access_grants_granted_by_id", "access_grants", ["granted_by_id"])

    op.create_table(
        "access_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("requester_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("target_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("permissions_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("scope_type", sa.String(length=30), nullable=False),
        sa.Column("scope_id", sa.Integer(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="pending"),
        sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("decision_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_access_requests_requester_id", "access_requests", ["requester_id"])
    op.create_index("ix_access_requests_target_user_id", "access_requests", ["target_user_id"])
    op.create_index("ix_access_requests_scope_type", "access_requests", ["scope_type"])
    op.create_index("ix_access_requests_scope_id", "access_requests", ["scope_id"])
    op.create_index("ix_access_requests_status", "access_requests", ["status"])

    for table in ("test_configs", "courses"):
        op.add_column(table, sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True))
        op.add_column(table, sa.Column("content_origin", sa.String(length=30), nullable=False, server_default="official"))
        op.add_column(table, sa.Column("approval_status", sa.String(length=30), nullable=False, server_default="draft"))
        op.add_column(table, sa.Column("submitted_for_approval_at", sa.DateTime(), nullable=True))
        op.add_column(table, sa.Column("approved_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True))
        op.add_column(table, sa.Column("approved_at", sa.DateTime(), nullable=True))
        op.add_column(table, sa.Column("rejected_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True))
        op.add_column(table, sa.Column("rejected_at", sa.DateTime(), nullable=True))
        op.add_column(table, sa.Column("rejection_note", sa.Text(), nullable=False, server_default=""))
        op.add_column(table, sa.Column("official_verified_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True))
        op.add_column(table, sa.Column("official_verified_at", sa.DateTime(), nullable=True))
        op.create_index(f"ix_{table}_created_by_id", table, ["created_by_id"])
        op.create_index(f"ix_{table}_content_origin", table, ["content_origin"])
        op.create_index(f"ix_{table}_approval_status", table, ["approval_status"])

    op.add_column("courses", sa.Column("approved_revision_id", sa.Integer(), nullable=True))
    op.create_index("ix_courses_approved_revision_id", "courses", ["approved_revision_id"])

    op.create_table(
        "course_revisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("courses.id"), nullable=False),
        sa.Column("revision_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="published"),
        sa.Column("snapshot_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("approved_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("approved_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_course_revisions_course_id", "course_revisions", ["course_id"])
    op.create_index("ix_course_revisions_status", "course_revisions", ["status"])


def downgrade() -> None:
    op.drop_index("ix_course_revisions_status", table_name="course_revisions")
    op.drop_index("ix_course_revisions_course_id", table_name="course_revisions")
    op.drop_table("course_revisions")

    op.drop_index("ix_courses_approved_revision_id", table_name="courses")
    op.drop_column("courses", "approved_revision_id")

    for table in ("courses", "test_configs"):
        op.drop_index(f"ix_{table}_approval_status", table_name=table)
        op.drop_index(f"ix_{table}_content_origin", table_name=table)
        op.drop_index(f"ix_{table}_created_by_id", table_name=table)
        for column in (
            "official_verified_at",
            "official_verified_by_id",
            "rejection_note",
            "rejected_at",
            "rejected_by_id",
            "approved_at",
            "approved_by_id",
            "submitted_for_approval_at",
            "approval_status",
            "content_origin",
            "created_by_id",
        ):
            op.drop_column(table, column)

    op.drop_index("ix_access_requests_status", table_name="access_requests")
    op.drop_index("ix_access_requests_scope_id", table_name="access_requests")
    op.drop_index("ix_access_requests_scope_type", table_name="access_requests")
    op.drop_index("ix_access_requests_target_user_id", table_name="access_requests")
    op.drop_index("ix_access_requests_requester_id", table_name="access_requests")
    op.drop_table("access_requests")

    op.drop_index("ix_access_grants_granted_by_id", table_name="access_grants")
    op.drop_index("ix_access_grants_scope_id", table_name="access_grants")
    op.drop_index("ix_access_grants_scope_type", table_name="access_grants")
    op.drop_index("ix_access_grants_permission", table_name="access_grants")
    op.drop_index("ix_access_grants_user_id", table_name="access_grants")
    op.drop_table("access_grants")
