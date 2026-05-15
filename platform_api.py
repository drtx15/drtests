from __future__ import annotations

import datetime as dt
import csv
import hashlib
import io
import json
import math
import os
import re
import secrets
import smtplib
import uuid
import xml.etree.ElementTree as ET
from email.message import EmailMessage
from enum import Enum
from html.parser import HTMLParser
from typing import Annotated
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import jwt
from env_loader import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, create_engine, delete, func, inspect, or_, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

try:
    from minio import Minio
    from minio.error import S3Error
except Exception:  # pragma: no cover - optional until MinIO is configured in an environment
    Minio = None
    S3Error = Exception


load_dotenv()


def normalize_database_url(url: str) -> str:
    value = (url or "").strip()
    if not value:
        raise RuntimeError("DATABASE_URL must be set. Configure PostgreSQL in .env before starting the API.")
    if value.startswith("postgres://"):
        value = value.replace("postgres://", "postgresql://", 1)
    if value.startswith("postgresql+psycopg2://"):
        value = value.replace("postgresql+psycopg2://", "postgresql+psycopg://", 1)
    if value.startswith("postgresql://"):
        value = value.replace("postgresql://", "postgresql+psycopg://", 1)
    if value.startswith("postgresql+psycopg://"):
        split_value = urlsplit(value)
        raw_pairs = parse_qsl(split_value.query, keep_blank_values=True)
        filtered_pairs = []
        for key, query_value in raw_pairs:
            # Some providers show helper params for ORMs/poolers that psycopg/libpq does not accept.
            if key.lower() in {"pgbouncer", "connection_limit", "pool_timeout"}:
                continue
            filtered_pairs.append((key, query_value))
        if not any(key.lower() == "sslmode" for key, _ in filtered_pairs):
            filtered_pairs.append(("sslmode", "require"))
        value = urlunsplit(
            (
                split_value.scheme,
                split_value.netloc,
                split_value.path,
                urlencode(filtered_pairs),
                split_value.fragment,
            )
        )
    return value


DATABASE_URL = normalize_database_url(os.getenv("DATABASE_URL", ""))
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))
MAX_CHEAT_VIOLATIONS = int(os.getenv("MAX_CHEAT_VIOLATIONS", "3"))

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_SENDER = os.getenv("SMTP_SENDER", SMTP_USERNAME or "noreply@example.com")
PROFILE_PICTURE_MAX_BYTES = 2 * 1024 * 1024
PROFILE_PICTURE_WEB_PREFIX = "/static/uploads/profile-pictures/"
PROFILE_PICTURE_DIR = os.path.join("static", "uploads", "profile-pictures")
PROFILE_PICTURE_CONTENT_TYPES = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/webp": "webp",
}
PUBLIC_PROFILE_DEFAULT_COLORS = {
    "public_profile_accent_color": "#28566a",
    "public_profile_page_background_color": "#0f1418",
    "public_profile_panel_color": "#151b20",
    "public_profile_text_color": "#f4f7f8",
    "public_profile_muted_color": "#aebbc4",
    "public_profile_border_color": "#35414a",
    "public_profile_success_color": "#8fd19e",
    "public_profile_failure_color": "#ff9187",
    "public_profile_warning_color": "#e5bb76",
    "public_profile_banner_overlay_color": "#071014",
}
PUBLIC_PROFILE_SCORE_SECTION_KEYS = ("score", "outcomes", "totals")
PUBLIC_PROFILE_DEFAULT_SECTION_ORDER = "score,outcomes,totals,topics,weekly,recent,achievements"
PUBLIC_PROFILE_SECTION_KEYS = {"score", "outcomes", "totals", "topics", "weekly", "recent", "achievements", "stats"}
PUBLIC_PROFILE_LAYOUT_WIDTHS = {"full", "wide", "half", "third"}
PUBLIC_PROFILE_LAYOUT_DENSITIES = {"compact", "normal", "tall"}
PUBLIC_PROFILE_LAYOUT_ALIGNS = {"stretch", "left", "center", "right"}
PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT_MAP = {
    "score": {"width": "half", "density": "normal", "align": "stretch"},
    "outcomes": {"width": "half", "density": "normal", "align": "stretch"},
    "totals": {"width": "full", "density": "compact", "align": "stretch"},
    "topics": {"width": "full", "density": "normal", "align": "stretch"},
    "weekly": {"width": "half", "density": "normal", "align": "stretch"},
    "recent": {"width": "half", "density": "normal", "align": "stretch"},
    "achievements": {"width": "full", "density": "compact", "align": "stretch"},
}
PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT = json.dumps(PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT_MAP, separators=(",", ":"))
PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT = 6
PUBLIC_PROFILE_RECENT_ATTEMPTS_MAX = 20
PUBLIC_PROFILE_AVATAR_SHAPES = {"circle", "rounded", "square"}
PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE = "circle"
PUBLIC_PROFILE_ANIMATION_STYLES = {"none", "breath", "shine", "glow", "float", "pulse"}
PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE = "none"
PUBLIC_PROFILE_NUMERIC_DEFAULTS = {
    "public_profile_panel_opacity": 94,
    "public_profile_block_opacity": 88,
    "public_profile_background_dim": 60,
    "public_profile_background_blur": 0,
    "public_profile_banner_height": 160,
    "public_profile_banner_opacity": 58,
    "public_profile_banner_depth": 360,
    "public_profile_card_radius": 8,
    "public_profile_content_width": 1120,
    "public_profile_section_gap": 18,
}
LEARNING_ASSET_MAX_BYTES = int(os.getenv("LEARNING_ASSET_MAX_BYTES", str(500 * 1024 * 1024)))
LEARNING_ASSET_WEB_PREFIX = "/static/uploads/learning-assets/"
LEARNING_ASSET_DIR = os.getenv("LEARNING_ASSET_DIR", os.path.join("static", "uploads", "learning-assets"))
LEARNING_ASSET_BUCKET = os.getenv("MINIO_BUCKET", "learning-assets")
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "")
MINIO_SECURE = os.getenv("MINIO_SECURE", "false").lower() in {"1", "true", "yes"}
MINIO_PUBLIC_ENDPOINT = os.getenv("MINIO_PUBLIC_ENDPOINT", MINIO_ENDPOINT)
MINIO_SIGNED_URL_SECONDS = int(os.getenv("MINIO_SIGNED_URL_SECONDS", "900"))
ALLOWED_LEARNING_ASSET_TYPES = {
    "image/png",
    "image/jpeg",
    "image/webp",
    "image/gif",
    "video/mp4",
    "video/webm",
    "application/pdf",
    "text/plain",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


class Base(DeclarativeBase):
    pass


class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    USER = "user"


class AccessScopeType(str, Enum):
    SITE = "site"
    COURSE = "course"
    ASSESSMENT = "assessment"
    GROUP = "group"


class AccessRequestStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELED = "canceled"


class ContentOrigin(str, Enum):
    OFFICIAL = "official"
    USER_CREATED = "user_created"


class ContentApprovalStatus(str, Enum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    REJECTED = "rejected"
    PUBLISHED = "published"
    CHANGES_PENDING = "changes_pending"


class AttemptStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    ABANDONED = "abandoned"


class TestConfigStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    INACTIVE = "inactive"


class TestVersionStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class QuestionType(str, Enum):
    TRUE_FALSE = "true_false"
    MULTIPLE_CHOICE = "multiple_choice"
    ONE_ANSWER = "one_answer"
    OPEN_QUESTION = "open_question"


class AssessmentVisibility(str, Enum):
    PUBLIC = "public"
    ASSIGNMENT_ONLY = "assignment_only"
    COURSE_GATED = "course_gated"
    PRIVATE = "private"


class AssignmentRecipientType(str, Enum):
    USER = "user"
    GROUP = "group"


class CourseStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class CourseVisibility(str, Enum):
    PUBLIC = "public"
    ASSIGNMENT_ONLY = "assignment_only"
    PRIVATE = "private"


class CourseBlockType(str, Enum):
    RICH_TEXT = "rich_text"
    IMAGE = "image"
    VIDEO = "video"
    FILE = "file"
    LINK = "link"
    ASSESSMENT = "assessment"
    PROJECT = "project"
    DISCUSSION = "discussion"
    EXTERNAL_TOOL = "external_tool"


class CourseGateType(str, Enum):
    NONE = "none"
    PRE_TEST = "pre_test"
    INLINE = "inline"
    FINAL = "final"
    AFTER_COMPLETION = "after_completion"


class LearningProgressStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    LOCKED = "locked"
    FAILED = "failed"
    ABANDONED = "abandoned"


class LearningAssignmentTargetType(str, Enum):
    COURSE = "course"
    ASSESSMENT = "assessment"


class AwardType(str, Enum):
    CERTIFICATE = "certificate"
    BADGE = "badge"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    role: Mapped[str] = mapped_column(String(20), default=UserRole.USER.value)
    credits: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    profile_public: Mapped[bool] = mapped_column(Boolean, default=False)
    profile_picture_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    show_public_awards: Mapped[bool] = mapped_column(Boolean, default=False)
    public_profile_headline: Mapped[str | None] = mapped_column(String(160), nullable=True)
    public_profile_bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    public_profile_background_url: Mapped[str | None] = mapped_column(String(800), nullable=True)
    public_profile_page_background_url: Mapped[str | None] = mapped_column(String(800), nullable=True)
    public_profile_accent_color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    public_profile_page_background_color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    public_profile_panel_color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    public_profile_text_color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    public_profile_muted_color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    public_profile_border_color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    public_profile_success_color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    public_profile_failure_color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    public_profile_warning_color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    public_profile_banner_overlay_color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    public_profile_panel_opacity: Mapped[int] = mapped_column(Integer, default=PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_panel_opacity"])
    public_profile_block_opacity: Mapped[int] = mapped_column(Integer, default=PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_block_opacity"])
    public_profile_background_dim: Mapped[int] = mapped_column(Integer, default=PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_background_dim"])
    public_profile_background_blur: Mapped[int] = mapped_column(Integer, default=PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_background_blur"])
    public_profile_banner_height: Mapped[int] = mapped_column(Integer, default=PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_height"])
    public_profile_banner_opacity: Mapped[int] = mapped_column(Integer, default=PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_opacity"])
    public_profile_banner_depth: Mapped[int] = mapped_column(Integer, default=PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_depth"])
    public_profile_card_radius: Mapped[int] = mapped_column(Integer, default=PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_card_radius"])
    public_profile_content_width: Mapped[int] = mapped_column(Integer, default=PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_content_width"])
    public_profile_section_gap: Mapped[int] = mapped_column(Integer, default=PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_section_gap"])
    public_profile_avatar_shape: Mapped[str] = mapped_column(String(20), default=PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE)
    public_profile_animation_style: Mapped[str] = mapped_column(String(20), default=PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE)
    public_profile_section_order: Mapped[str] = mapped_column(String(240), default=PUBLIC_PROFILE_DEFAULT_SECTION_ORDER)
    public_profile_section_layout: Mapped[str] = mapped_column(Text, default=PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT)
    public_profile_show_avatar: Mapped[bool] = mapped_column(Boolean, default=True)
    public_profile_show_banner: Mapped[bool] = mapped_column(Boolean, default=True)
    public_profile_show_bio: Mapped[bool] = mapped_column(Boolean, default=True)
    public_profile_show_stats: Mapped[bool] = mapped_column(Boolean, default=True)
    public_profile_show_score: Mapped[bool] = mapped_column(Boolean, default=True)
    public_profile_show_outcomes: Mapped[bool] = mapped_column(Boolean, default=True)
    public_profile_show_totals: Mapped[bool] = mapped_column(Boolean, default=True)
    public_profile_show_topics: Mapped[bool] = mapped_column(Boolean, default=True)
    public_profile_show_recent: Mapped[bool] = mapped_column(Boolean, default=True)
    public_profile_recent_attempts_limit: Mapped[int] = mapped_column(Integer, default=PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT)
    public_profile_show_weekly: Mapped[bool] = mapped_column(Boolean, default=True)
    public_profile_show_email: Mapped[bool] = mapped_column(Boolean, default=False)
    public_profile_show_role: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    attempts: Mapped[list["Attempt"]] = relationship(back_populates="user")
    awards: Mapped[list["Award"]] = relationship(back_populates="user")


class AccessGrant(Base):
    __tablename__ = "access_grants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    permission: Mapped[str] = mapped_column(String(80), index=True)
    scope_type: Mapped[str] = mapped_column(String(30), default=AccessScopeType.SITE.value, index=True)
    scope_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    granted_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    expires_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    user: Mapped[User] = relationship(foreign_keys=[user_id])
    granted_by: Mapped[User | None] = relationship(foreign_keys=[granted_by_id])


class AccessRequest(Base):
    __tablename__ = "access_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    requester_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    target_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    permissions_json: Mapped[str] = mapped_column(Text, default="[]")
    scope_type: Mapped[str] = mapped_column(String(30), index=True)
    scope_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default=AccessRequestStatus.PENDING.value, index=True)
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    decision_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    reviewed_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)

    requester: Mapped[User] = relationship(foreign_keys=[requester_id])
    target_user: Mapped[User] = relationship(foreign_keys=[target_user_id])
    reviewed_by: Mapped[User | None] = relationship(foreign_keys=[reviewed_by_id])


class TestConfig(Base):
    __tablename__ = "test_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    topic_name: Mapped[str] = mapped_column(String(120), index=True)
    level_name: Mapped[str] = mapped_column(String(120), index=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=900)
    passing_percent: Mapped[float] = mapped_column(Float, default=60.0)
    questions_per_attempt: Mapped[int] = mapped_column(Integer, default=0)
    shuffle_options: Mapped[bool] = mapped_column(Boolean, default=True)
    max_cheat_violations: Mapped[int] = mapped_column(Integer, default=MAX_CHEAT_VIOLATIONS)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(String(20), default=TestConfigStatus.ACTIVE.value, index=True)
    published_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("test_versions.id", use_alter=True, name="fk_test_configs_published_version_id"),
        nullable=True,
    )
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    content_origin: Mapped[str] = mapped_column(String(30), default=ContentOrigin.OFFICIAL.value, index=True)
    approval_status: Mapped[str] = mapped_column(String(30), default=ContentApprovalStatus.DRAFT.value, index=True)
    submitted_for_approval_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    approved_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    rejected_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    rejected_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    rejection_note: Mapped[str] = mapped_column(Text, default="")
    official_verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    official_verified_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    review_show_section_breakdown: Mapped[bool] = mapped_column(Boolean, default=True)
    review_show_wrong_answers: Mapped[bool] = mapped_column(Boolean, default=True)
    review_show_correct_answers: Mapped[bool] = mapped_column(Boolean, default=True)
    review_show_open_answers: Mapped[bool] = mapped_column(Boolean, default=True)
    review_show_time_spent: Mapped[bool] = mapped_column(Boolean, default=True)
    certificate_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    badge_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    badge_threshold_percent: Mapped[float] = mapped_column(Float, default=90.0)
    badge_asset: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessment_visibility: Mapped[str] = mapped_column(String(30), default=AssessmentVisibility.PUBLIC.value, index=True)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    sections: Mapped[list["TestSection"]] = relationship(
        back_populates="test_config",
        cascade="all,delete",
        order_by="TestSection.position",
    )
    questions: Mapped[list["Question"]] = relationship(back_populates="test_config", cascade="all,delete")
    attempts: Mapped[list["Attempt"]] = relationship(back_populates="test_config")
    versions: Mapped[list["TestVersion"]] = relationship(
        back_populates="test_config",
        cascade="all,delete",
        foreign_keys="TestVersion.test_config_id",
        order_by="TestVersion.version_number",
    )
    published_version: Mapped["TestVersion | None"] = relationship(
        foreign_keys=[published_version_id],
        post_update=True,
    )
    created_by: Mapped[User | None] = relationship(foreign_keys=[created_by_id])
    approved_by: Mapped[User | None] = relationship(foreign_keys=[approved_by_id])
    official_verified_by: Mapped[User | None] = relationship(foreign_keys=[official_verified_by_id])


class TestSection(Base):
    __tablename__ = "test_sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    test_config_id: Mapped[int] = mapped_column(ForeignKey("test_configs.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    position: Mapped[int] = mapped_column(Integer, default=1)
    questions_per_attempt: Mapped[int] = mapped_column(Integer, default=0)
    shuffle_questions: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    test_config: Mapped[TestConfig] = relationship(back_populates="sections")
    questions: Mapped[list["Question"]] = relationship(back_populates="section")


class TestVersion(Base):
    __tablename__ = "test_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    test_config_id: Mapped[int] = mapped_column(ForeignKey("test_configs.id"), index=True)
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default=TestVersionStatus.DRAFT.value, index=True)
    topic_name: Mapped[str] = mapped_column(String(120))
    level_name: Mapped[str] = mapped_column(String(120))
    duration_seconds: Mapped[int] = mapped_column(Integer, default=900)
    passing_percent: Mapped[float] = mapped_column(Float, default=60.0)
    questions_per_attempt: Mapped[int] = mapped_column(Integer, default=0)
    shuffle_options: Mapped[bool] = mapped_column(Boolean, default=True)
    max_cheat_violations: Mapped[int] = mapped_column(Integer, default=MAX_CHEAT_VIOLATIONS)
    review_show_section_breakdown: Mapped[bool] = mapped_column(Boolean, default=True)
    review_show_wrong_answers: Mapped[bool] = mapped_column(Boolean, default=True)
    review_show_correct_answers: Mapped[bool] = mapped_column(Boolean, default=True)
    review_show_open_answers: Mapped[bool] = mapped_column(Boolean, default=True)
    review_show_time_spent: Mapped[bool] = mapped_column(Boolean, default=True)
    certificate_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    badge_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    badge_threshold_percent: Mapped[float] = mapped_column(Float, default=90.0)
    badge_asset: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessment_visibility: Mapped[str] = mapped_column(String(30), default=AssessmentVisibility.PUBLIC.value, index=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    published_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)

    test_config: Mapped[TestConfig] = relationship(
        back_populates="versions",
        foreign_keys=[test_config_id],
    )
    version_questions: Mapped[list["TestVersionQuestion"]] = relationship(
        back_populates="test_version",
        cascade="all,delete",
        order_by="TestVersionQuestion.display_order",
    )


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    test_config_id: Mapped[int] = mapped_column(ForeignKey("test_configs.id"))
    section_id: Mapped[int | None] = mapped_column(ForeignKey("test_sections.id"), nullable=True, index=True)
    current_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("question_versions.id", use_alter=True, name="fk_questions_current_version_id"),
        nullable=True,
    )
    question_text: Mapped[str] = mapped_column(Text)
    options_json: Mapped[str] = mapped_column(Text)
    correct_index: Mapped[int] = mapped_column(Integer)
    question_type: Mapped[str] = mapped_column(String(30), default=QuestionType.ONE_ANSWER.value)
    points: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    test_config: Mapped[TestConfig] = relationship(back_populates="questions")
    section: Mapped[TestSection | None] = relationship(back_populates="questions")
    versions: Mapped[list["QuestionVersion"]] = relationship(
        back_populates="question",
        cascade="all,delete",
        foreign_keys="QuestionVersion.question_id",
        order_by="QuestionVersion.version_number",
    )
    current_version: Mapped["QuestionVersion | None"] = relationship(
        foreign_keys=[current_version_id],
        post_update=True,
    )


class QuestionVersion(Base):
    __tablename__ = "question_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), index=True)
    test_config_id: Mapped[int] = mapped_column(ForeignKey("test_configs.id"), index=True)
    section_id: Mapped[int | None] = mapped_column(ForeignKey("test_sections.id"), nullable=True, index=True)
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    question_text: Mapped[str] = mapped_column(Text)
    options_json: Mapped[str] = mapped_column(Text)
    correct_index: Mapped[int] = mapped_column(Integer, default=0)
    question_type: Mapped[str] = mapped_column(String(30), default=QuestionType.ONE_ANSWER.value)
    points: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    question: Mapped[Question] = relationship(back_populates="versions", foreign_keys=[question_id])


class TestVersionQuestion(Base):
    __tablename__ = "test_version_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    test_version_id: Mapped[int] = mapped_column(ForeignKey("test_versions.id"), index=True)
    question_version_id: Mapped[int] = mapped_column(ForeignKey("question_versions.id"), index=True)
    source_question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), index=True)
    source_section_id: Mapped[int | None] = mapped_column(ForeignKey("test_sections.id"), nullable=True, index=True)
    section_title: Mapped[str] = mapped_column(String(160), default="Main Section")
    section_position: Mapped[int] = mapped_column(Integer, default=1)
    section_questions_per_attempt: Mapped[int] = mapped_column(Integer, default=0)
    section_shuffle_questions: Mapped[bool] = mapped_column(Boolean, default=True)
    display_order: Mapped[int] = mapped_column(Integer, default=1)

    test_version: Mapped[TestVersion] = relationship(back_populates="version_questions")
    question_version: Mapped[QuestionVersion] = relationship()


class Attempt(Base):
    __tablename__ = "attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    test_config_id: Mapped[int] = mapped_column(ForeignKey("test_configs.id"))
    test_version_id: Mapped[int | None] = mapped_column(ForeignKey("test_versions.id"), nullable=True, index=True)
    assignment_id: Mapped[int | None] = mapped_column(ForeignKey("assignments.id"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default=AttemptStatus.IN_PROGRESS.value)
    started_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    ended_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    total_questions: Mapped[int] = mapped_column(Integer, default=0)
    max_score: Mapped[int] = mapped_column(Integer, default=0)
    question_variants_json: Mapped[str] = mapped_column(Text, default="{}")
    cheat_violations: Mapped[int] = mapped_column(Integer, default=0)
    disqualified: Mapped[bool] = mapped_column(Boolean, default=False)
    passed: Mapped[bool] = mapped_column(Boolean, default=False)
    legacy_summary_only: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped[User] = relationship(back_populates="attempts")
    test_config: Mapped[TestConfig] = relationship(back_populates="attempts")
    test_version: Mapped[TestVersion | None] = relationship()
    answers: Mapped[list["AttemptAnswer"]] = relationship(back_populates="attempt", cascade="all,delete")


class AttemptAnswer(Base):
    __tablename__ = "attempt_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("attempts.id"), index=True)
    question_id: Mapped[int | None] = mapped_column(ForeignKey("questions.id"), nullable=True, index=True)
    question_version_id: Mapped[int | None] = mapped_column(ForeignKey("question_versions.id"), nullable=True, index=True)
    test_version_question_id: Mapped[int | None] = mapped_column(ForeignKey("test_version_questions.id"), nullable=True)
    section_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section_title: Mapped[str] = mapped_column(String(160), default="Main Section")
    section_position: Mapped[int] = mapped_column(Integer, default=1)
    display_order: Mapped[int] = mapped_column(Integer, default=1)
    question_text: Mapped[str] = mapped_column(Text)
    question_type: Mapped[str] = mapped_column(String(30), default=QuestionType.ONE_ANSWER.value)
    selected_answer_json: Mapped[str] = mapped_column(Text, default="{}")
    correct_answer_json: Mapped[str] = mapped_column(Text, default="{}")
    open_answer_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    awarded_points: Mapped[int] = mapped_column(Integer, default=0)
    max_points: Mapped[int] = mapped_column(Integer, default=1)
    time_spent_seconds: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    attempt: Mapped[Attempt] = relationship(back_populates="answers")
    question_version: Mapped[QuestionVersion | None] = relationship()


class Group(Base):
    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)


class GroupMembership(Base):
    __tablename__ = "group_memberships"

    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)


class Assignment(Base):
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    test_config_id: Mapped[int] = mapped_column(ForeignKey("test_configs.id"), index=True)
    test_version_id: Mapped[int | None] = mapped_column(ForeignKey("test_versions.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    deadline_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    attempts_allowed: Mapped[int] = mapped_column(Integer, default=1)
    required: Mapped[bool] = mapped_column(Boolean, default=True)
    pass_required: Mapped[bool] = mapped_column(Boolean, default=True)
    consume_credits: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    recipients: Mapped[list["AssignmentRecipient"]] = relationship(back_populates="assignment", cascade="all,delete")


class AssignmentRecipient(Base):
    __tablename__ = "assignment_recipients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assignment_id: Mapped[int] = mapped_column(ForeignKey("assignments.id"), index=True)
    recipient_type: Mapped[str] = mapped_column(String(20), default=AssignmentRecipientType.USER.value)
    recipient_id: Mapped[int] = mapped_column(Integer, index=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    assignment: Mapped[Assignment] = relationship(back_populates="recipients")


class Award(Base):
    __tablename__ = "awards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    attempt_id: Mapped[int | None] = mapped_column(ForeignKey("attempts.id"), nullable=True, index=True)
    test_config_id: Mapped[int | None] = mapped_column(ForeignKey("test_configs.id"), nullable=True, index=True)
    test_version_id: Mapped[int | None] = mapped_column(ForeignKey("test_versions.id"), nullable=True, index=True)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id"), nullable=True, index=True)
    award_type: Mapped[str] = mapped_column(String(30), default=AwardType.BADGE.value)
    title: Mapped[str] = mapped_column(String(220))
    public_visible: Mapped[bool] = mapped_column(Boolean, default=False)
    asset_svg: Mapped[str | None] = mapped_column(Text, nullable=True)
    issued_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    user: Mapped[User] = relationship(back_populates="awards")


class UserFollow(Base):
    __tablename__ = "user_follows"

    follower_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    following_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)


class TestComment(Base):
    __tablename__ = "test_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    test_config_id: Mapped[int] = mapped_column(ForeignKey("test_configs.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)


class Asset(Base):
    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    filename: Mapped[str] = mapped_column(String(255))
    object_key: Mapped[str] = mapped_column(String(600), unique=True, index=True)
    content_type: Mapped[str] = mapped_column(String(120))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    storage_backend: Mapped[str] = mapped_column(String(30), default="local")
    public_url: Mapped[str | None] = mapped_column(String(800), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)


class Course(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(220), index=True)
    slug: Mapped[str] = mapped_column(String(240), unique=True, index=True)
    subtitle: Mapped[str] = mapped_column(String(260), default="")
    summary: Mapped[str] = mapped_column(Text, default="")
    level: Mapped[str] = mapped_column(String(80), default="")
    language: Mapped[str] = mapped_column(String(80), default="English")
    instructor_name: Mapped[str] = mapped_column(String(160), default="")
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=0)
    skills_json: Mapped[str] = mapped_column(Text, default="[]")
    learning_objectives_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(20), default=CourseStatus.DRAFT.value, index=True)
    visibility: Mapped[str] = mapped_column(String(30), default=CourseVisibility.PRIVATE.value, index=True)
    cover_asset_id: Mapped[int | None] = mapped_column(ForeignKey("assets.id"), nullable=True)
    cover_url: Mapped[str | None] = mapped_column(String(800), nullable=True)
    xp_reward: Mapped[int] = mapped_column(Integer, default=100)
    completion_badge_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    certificate_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    badge_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    strict_media: Mapped[bool] = mapped_column(Boolean, default=False)
    max_media_violations: Mapped[int] = mapped_column(Integer, default=3)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    content_origin: Mapped[str] = mapped_column(String(30), default=ContentOrigin.OFFICIAL.value, index=True)
    approval_status: Mapped[str] = mapped_column(String(30), default=ContentApprovalStatus.DRAFT.value, index=True)
    submitted_for_approval_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    approved_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    rejected_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    rejected_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    rejection_note: Mapped[str] = mapped_column(Text, default="")
    official_verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    official_verified_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    approved_revision_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    published_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)

    created_by: Mapped[User | None] = relationship(foreign_keys=[created_by_id])
    approved_by: Mapped[User | None] = relationship(foreign_keys=[approved_by_id])
    official_verified_by: Mapped[User | None] = relationship(foreign_keys=[official_verified_by_id])
    chapters: Mapped[list["CourseChapter"]] = relationship(
        back_populates="course",
        cascade="all,delete",
        order_by="CourseChapter.position",
    )


class CourseChapter(Base):
    __tablename__ = "course_chapters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)
    title: Mapped[str] = mapped_column(String(220))
    description: Mapped[str] = mapped_column(Text, default="")
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=0)
    learning_objectives_json: Mapped[str] = mapped_column(Text, default="[]")
    position: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    course: Mapped[Course] = relationship(back_populates="chapters")
    sections: Mapped[list["CourseSection"]] = relationship(
        back_populates="chapter",
        cascade="all,delete",
        order_by="CourseSection.position",
    )


class CourseSection(Base):
    __tablename__ = "course_sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chapter_id: Mapped[int] = mapped_column(ForeignKey("course_chapters.id"), index=True)
    title: Mapped[str] = mapped_column(String(220))
    description: Mapped[str] = mapped_column(Text, default="")
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=0)
    position: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    chapter: Mapped[CourseChapter] = relationship(back_populates="sections")
    blocks: Mapped[list["CourseBlock"]] = relationship(
        back_populates="section",
        cascade="all,delete",
        order_by="CourseBlock.position",
    )


class CourseBlock(Base):
    __tablename__ = "course_blocks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    section_id: Mapped[int] = mapped_column(ForeignKey("course_sections.id"), index=True)
    title: Mapped[str] = mapped_column(String(220))
    description: Mapped[str] = mapped_column(Text, default="")
    block_type: Mapped[str] = mapped_column(String(30), default=CourseBlockType.RICH_TEXT.value, index=True)
    position: Mapped[int] = mapped_column(Integer, default=1)
    required: Mapped[bool] = mapped_column(Boolean, default=True)
    content_json: Mapped[str] = mapped_column(Text, default="{}")
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=0)
    alt_text: Mapped[str] = mapped_column(Text, default="")
    transcript: Mapped[str] = mapped_column(Text, default="")
    source_label: Mapped[str] = mapped_column(String(220), default="")
    rubric_json: Mapped[str] = mapped_column(Text, default="{}")
    completion_rule: Mapped[str] = mapped_column(String(40), default="manual")
    asset_id: Mapped[int | None] = mapped_column(ForeignKey("assets.id"), nullable=True)
    external_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    test_config_id: Mapped[int | None] = mapped_column(ForeignKey("test_configs.id"), nullable=True, index=True)
    gate_type: Mapped[str] = mapped_column(String(30), default=CourseGateType.NONE.value, index=True)
    completion_threshold_percent: Mapped[int] = mapped_column(Integer, default=95)
    strict_media: Mapped[bool] = mapped_column(Boolean, default=False)
    max_media_violations: Mapped[int] = mapped_column(Integer, default=3)
    xp_reward: Mapped[int] = mapped_column(Integer, default=10)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    section: Mapped[CourseSection] = relationship(back_populates="blocks")
    asset: Mapped[Asset | None] = relationship()
    test_config: Mapped[TestConfig | None] = relationship()


class CourseRevision(Base):
    __tablename__ = "course_revisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)
    revision_number: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(30), default=ContentApprovalStatus.PUBLISHED.value, index=True)
    snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    approved_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)

    course: Mapped[Course] = relationship()
    created_by: Mapped[User | None] = relationship(foreign_keys=[created_by_id])
    approved_by: Mapped[User | None] = relationship(foreign_keys=[approved_by_id])


class CourseProgress(Base):
    __tablename__ = "course_progress"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(30), default=LearningProgressStatus.IN_PROGRESS.value, index=True)
    percent_complete: Mapped[float] = mapped_column(Float, default=0.0)
    enrollment_source: Mapped[str] = mapped_column(String(40), default="self")
    assignment_id: Mapped[int | None] = mapped_column(ForeignKey("learning_assignments.id"), nullable=True, index=True)
    deadline_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    last_activity_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    xp_awarded: Mapped[bool] = mapped_column(Boolean, default=False)
    badge_awarded_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    certificate_awarded_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    completed_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)


class CourseBlockProgress(Base):
    __tablename__ = "course_block_progress"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), index=True)
    block_id: Mapped[int] = mapped_column(ForeignKey("course_blocks.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(30), default=LearningProgressStatus.IN_PROGRESS.value, index=True)
    progress_percent: Mapped[float] = mapped_column(Float, default=0.0)
    media_position_seconds: Mapped[int] = mapped_column(Integer, default=0)
    media_duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    response_text: Mapped[str] = mapped_column(Text, default="")
    violations: Mapped[int] = mapped_column(Integer, default=0)
    attempt_id: Mapped[int | None] = mapped_column(ForeignKey("attempts.id"), nullable=True, index=True)
    completed_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)


class LearningEvent(Base):
    __tablename__ = "learning_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id"), nullable=True, index=True)
    block_id: Mapped[int | None] = mapped_column(ForeignKey("course_blocks.id"), nullable=True, index=True)
    test_config_id: Mapped[int | None] = mapped_column(ForeignKey("test_configs.id"), nullable=True, index=True)
    attempt_id: Mapped[int | None] = mapped_column(ForeignKey("attempts.id"), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(60), index=True)
    xp: Mapped[int] = mapped_column(Integer, default=0)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    unique_key: Mapped[str | None] = mapped_column(String(300), unique=True, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)


class LearningAssignment(Base):
    __tablename__ = "learning_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    target_type: Mapped[str] = mapped_column(String(30), default=LearningAssignmentTargetType.COURSE.value, index=True)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id"), nullable=True, index=True)
    test_config_id: Mapped[int | None] = mapped_column(ForeignKey("test_configs.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(220))
    deadline_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    required: Mapped[bool] = mapped_column(Boolean, default=True)
    pass_required: Mapped[bool] = mapped_column(Boolean, default=True)
    consume_credits: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    recipients: Mapped[list["LearningAssignmentRecipient"]] = relationship(back_populates="assignment", cascade="all,delete")


class LearningAssignmentRecipient(Base):
    __tablename__ = "learning_assignment_recipients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assignment_id: Mapped[int] = mapped_column(ForeignKey("learning_assignments.id"), index=True)
    recipient_type: Mapped[str] = mapped_column(String(20), default=AssignmentRecipientType.USER.value)
    recipient_id: Mapped[int] = mapped_column(Integer, index=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    assignment: Mapped[LearningAssignment] = relationship(back_populates="recipients")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        salt, expected = password_hash.split("$", 1)
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return secrets.compare_digest(actual, expected)


def create_access_token(user: User) -> str:
    expires_at = dt.datetime.utcnow() + dt.timedelta(minutes=JWT_EXPIRE_MINUTES)
    payload = {"sub": str(user.id), "role": user.role, "exp": expires_at}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def parse_question_type(value: str | None) -> QuestionType:
    try:
        return QuestionType(value or QuestionType.ONE_ANSWER.value)
    except ValueError:
        return QuestionType.ONE_ANSWER


def normalize_answer_text(value: str) -> str:
    return " ".join(str(value).strip().lower().split())


def parse_question_details(
    options_json: str,
    fallback_correct_index: int | None = None,
) -> tuple[list[str], list[int], list[str]]:
    try:
        value = json.loads(options_json)
    except json.JSONDecodeError as error:
        raise HTTPException(status_code=500, detail="Invalid options data in database.") from error
    options: list[str]
    correct_indices: list[int]
    accepted_answers: list[str] = []
    if isinstance(value, list):
        options = [str(item) for item in value]
        fallback = 0 if fallback_correct_index is None else int(fallback_correct_index)
        correct_indices = [fallback]
    elif isinstance(value, dict):
        raw_options = value.get("options")
        raw_correct_indices = value.get("correct_indices", [])
        raw_accepted_answers = value.get("accepted_answers", [])
        if not isinstance(raw_options, list):
            raise HTTPException(status_code=500, detail="Invalid options format in database.")
        if not isinstance(raw_correct_indices, list):
            raise HTTPException(status_code=500, detail="Invalid correct answer format in database.")
        if not isinstance(raw_accepted_answers, list):
            raise HTTPException(status_code=500, detail="Invalid accepted answer format in database.")
        options = [str(item) for item in raw_options]
        accepted_answers = [str(item).strip() for item in raw_accepted_answers if str(item).strip()]
        correct_indices = []
        for item in raw_correct_indices:
            try:
                index_value = int(item)
            except (TypeError, ValueError):
                continue
            if index_value >= 0:
                correct_indices.append(index_value)
        if not correct_indices:
            fallback = 0 if fallback_correct_index is None else int(fallback_correct_index)
            correct_indices = [fallback]
        correct_indices = sorted(set(correct_indices))
    else:
        raise HTTPException(status_code=500, detail="Invalid options format in database.")

    if not options and not accepted_answers:
        raise HTTPException(status_code=500, detail="Question answer data is empty in database.")
    valid_indices = [index for index in correct_indices if index < len(options)]
    if options and not valid_indices:
        valid_indices = [0]
    return options, valid_indices, accepted_answers


def parse_question_payload(options_json: str, fallback_correct_index: int | None = None) -> tuple[list[str], list[int]]:
    options, correct_indices, _ = parse_question_details(options_json, fallback_correct_index)
    return options, correct_indices


def build_question_payload(
    options: list[str],
    correct_indices: list[int],
    accepted_answers: list[str] | None = None,
) -> str:
    unique_indices = sorted(set(int(item) for item in correct_indices if int(item) >= 0))
    clean_accepted = [str(item).strip() for item in accepted_answers or [] if str(item).strip()]
    return json.dumps({"options": options, "correct_indices": unique_indices, "accepted_answers": clean_accepted})


def parse_options(options_json: str, fallback_correct_index: int | None = None) -> list[str]:
    options, _ = parse_question_payload(options_json, fallback_correct_index)
    return options


def parse_attempt_variants(value: str | None) -> list[dict]:
    if not value:
        return []
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        return []
    questions = data.get("questions") if isinstance(data, dict) else []
    return questions if isinstance(questions, list) else []


def validate_question_definition(
    question_type: QuestionType,
    options: list[str],
    correct_indices: list[int],
    accepted_answers: list[str],
) -> tuple[list[str], list[int], list[str]]:
    if question_type == QuestionType.TRUE_FALSE:
        clean_indices = sorted({int(item) for item in correct_indices if int(item) in {0, 1}})
        if len(clean_indices) != 1:
            raise HTTPException(status_code=400, detail="True/false questions require exactly one correct answer.")
        return ["True", "False"], clean_indices, []

    if question_type == QuestionType.OPEN_QUESTION:
        clean_answers = []
        seen_answers = set()
        for answer in accepted_answers:
            answer_text = str(answer).strip()
            answer_key = normalize_answer_text(answer_text)
            if answer_text and answer_key not in seen_answers:
                clean_answers.append(answer_text)
                seen_answers.add(answer_key)
        if not clean_answers:
            raise HTTPException(status_code=400, detail="Open questions require at least one accepted answer.")
        return [], [], clean_answers

    cleaned_options = [item.strip() for item in options]
    if len(cleaned_options) < 2:
        raise HTTPException(status_code=400, detail="At least 2 options are required.")
    if any(not item for item in cleaned_options):
        raise HTTPException(status_code=400, detail="All options are required.")
    if len(set(item.lower() for item in cleaned_options)) != len(cleaned_options):
        raise HTTPException(status_code=400, detail="Question options must be unique.")

    clean_correct_indices = sorted({int(item) for item in correct_indices if int(item) >= 0})
    if any(item >= len(cleaned_options) for item in clean_correct_indices):
        raise HTTPException(status_code=400, detail="Correct answer index is out of bounds.")
    if question_type == QuestionType.ONE_ANSWER and len(clean_correct_indices) != 1:
        raise HTTPException(status_code=400, detail="One-answer questions require exactly one correct answer.")
    if question_type == QuestionType.MULTIPLE_CHOICE and len(clean_correct_indices) < 2:
        raise HTTPException(status_code=400, detail="Multiple-choice questions require at least two correct answers.")
    return cleaned_options, clean_correct_indices, []


def question_max_score(attempt: "Attempt") -> int:
    return max(int(attempt.max_score or 0), int(attempt.total_questions or 0), 1)


def configured_attempt_question_count(config: "TestConfig") -> int:
    question_count = len(config.questions)
    requested = int(config.questions_per_attempt or 0)
    if requested <= 0:
        return question_count
    return min(requested, question_count)


def ordered_sections(config: "TestConfig") -> list["TestSection"]:
    return sorted(config.sections, key=lambda item: (int(item.position or 0), int(item.id or 0)))


def select_questions_for_attempt(config: "TestConfig", randomizer: secrets.SystemRandom) -> list["Question"]:
    sections = ordered_sections(config)
    selected_questions: list[Question] = []
    if sections:
        for section in sections:
            section_questions = [question for question in config.questions if question.section_id == section.id]
            section_questions.sort(key=lambda question: question.id)
            if section.shuffle_questions:
                randomizer.shuffle(section_questions)
            requested = int(section.questions_per_attempt or 0)
            if requested > 0:
                section_questions = section_questions[: min(requested, len(section_questions))]
            selected_questions.extend(section_questions)
    else:
        selected_questions = list(config.questions)
        randomizer.shuffle(selected_questions)

    requested_total = int(config.questions_per_attempt or 0)
    if requested_total > 0 and len(selected_questions) > requested_total:
        randomizer.shuffle(selected_questions)
        selected_questions = selected_questions[:requested_total]
    return selected_questions


def serialize_award(award: "Award") -> AwardOut:
    return AwardOut(
        id=award.id,
        award_type=AwardType(award.award_type),
        title=award.title,
        test_config_id=award.test_config_id,
        test_version_id=award.test_version_id,
        attempt_id=award.attempt_id,
        course_id=award.course_id,
        public_visible=bool(award.public_visible),
        asset_svg=award.asset_svg,
        issued_at=award.issued_at,
    )


def active_test_version(config: "TestConfig") -> "TestVersion | None":
    if config.published_version_id:
        return next((version for version in config.versions if version.id == config.published_version_id), None)
    published = [version for version in config.versions if version.status == TestVersionStatus.PUBLISHED.value]
    published.sort(key=lambda item: (int(item.version_number or 0), int(item.id or 0)), reverse=True)
    return published[0] if published else None


def ensure_question_version(db: Session, question: "Question") -> "QuestionVersion":
    if question.current_version_id:
        version = db.get(QuestionVersion, question.current_version_id)
        if version is not None:
            return version
    max_version = (
        db.scalar(select(func.max(QuestionVersion.version_number)).where(QuestionVersion.question_id == question.id))
        or 0
    )
    version = QuestionVersion(
        question_id=question.id,
        test_config_id=question.test_config_id,
        section_id=question.section_id,
        version_number=int(max_version) + 1,
        question_text=question.question_text,
        options_json=question.options_json,
        correct_index=question.correct_index,
        question_type=question.question_type,
        points=max(int(question.points or 1), 1),
    )
    db.add(version)
    db.flush()
    question.current_version_id = version.id
    return version


def create_question_version(db: Session, question: "Question") -> "QuestionVersion":
    max_version = (
        db.scalar(select(func.max(QuestionVersion.version_number)).where(QuestionVersion.question_id == question.id))
        or 0
    )
    version = QuestionVersion(
        question_id=question.id,
        test_config_id=question.test_config_id,
        section_id=question.section_id,
        version_number=int(max_version) + 1,
        question_text=question.question_text,
        options_json=question.options_json,
        correct_index=question.correct_index,
        question_type=question.question_type,
        points=max(int(question.points or 1), 1),
    )
    db.add(version)
    db.flush()
    question.current_version_id = version.id
    question.updated_at = dt.datetime.utcnow()
    return version


def publish_test_version(db: Session, config: "TestConfig") -> "TestVersion":
    if not config.questions:
        raise HTTPException(status_code=400, detail="Cannot publish a test without questions.")
    max_version = db.scalar(select(func.max(TestVersion.version_number)).where(TestVersion.test_config_id == config.id)) or 0
    previous_published = db.scalars(
        select(TestVersion).where(
            TestVersion.test_config_id == config.id,
            TestVersion.status == TestVersionStatus.PUBLISHED.value,
        )
    ).all()
    for previous in previous_published:
        previous.status = TestVersionStatus.ARCHIVED.value

    version = TestVersion(
        test_config_id=config.id,
        version_number=int(max_version) + 1,
        status=TestVersionStatus.PUBLISHED.value,
        topic_name=config.topic_name,
        level_name=config.level_name,
        duration_seconds=config.duration_seconds,
        passing_percent=config.passing_percent,
        questions_per_attempt=int(config.questions_per_attempt or 0),
        shuffle_options=bool(config.shuffle_options),
        max_cheat_violations=max(int(config.max_cheat_violations or MAX_CHEAT_VIOLATIONS), 1),
        review_show_section_breakdown=bool(config.review_show_section_breakdown),
        review_show_wrong_answers=bool(config.review_show_wrong_answers),
        review_show_correct_answers=bool(config.review_show_correct_answers),
        review_show_open_answers=bool(config.review_show_open_answers),
        review_show_time_spent=bool(config.review_show_time_spent),
        certificate_enabled=bool(config.certificate_enabled),
        badge_enabled=bool(config.badge_enabled),
        badge_threshold_percent=float(config.badge_threshold_percent or 90.0),
        badge_asset=config.badge_asset,
        assessment_visibility=config.assessment_visibility or AssessmentVisibility.PUBLIC.value,
        published_at=dt.datetime.utcnow(),
    )
    db.add(version)
    db.flush()

    ordered = []
    for section in ordered_sections(config):
        section_questions = [question for question in config.questions if question.section_id == section.id]
        section_questions.sort(key=lambda item: int(item.id or 0))
        for question in section_questions:
            ordered.append((section, question))
    unsectioned = [question for question in config.questions if question.section_id is None]
    unsectioned.sort(key=lambda item: int(item.id or 0))
    for question in unsectioned:
        ordered.append((None, question))

    for index, (section, question) in enumerate(ordered, start=1):
        question_version = ensure_question_version(db, question)
        db.add(
            TestVersionQuestion(
                test_version_id=version.id,
                question_version_id=question_version.id,
                source_question_id=question.id,
                source_section_id=section.id if section else None,
                section_title=section.title if section else "Main Section",
                section_position=max(int(section.position or 1), 1) if section else 1,
                section_questions_per_attempt=max(int(section.questions_per_attempt or 0), 0) if section else 0,
                section_shuffle_questions=bool(section.shuffle_questions) if section else True,
                display_order=index,
            )
        )

    config.published_version_id = version.id
    config.status = TestConfigStatus.ACTIVE.value
    config.is_active = True
    config.updated_at = dt.datetime.utcnow()
    db.flush()
    return version


def ensure_published_version_for_legacy_config(db: Session, config: "TestConfig") -> "TestVersion | None":
    version = active_test_version(config)
    if version is not None or not config.questions:
        return version
    if config.status == TestConfigStatus.DRAFT.value and not config.is_active:
        return None
    return publish_test_version(db, config)


def select_version_questions_for_attempt(
    version: "TestVersion",
    randomizer: secrets.SystemRandom,
) -> list["TestVersionQuestion"]:
    by_section: dict[tuple[int, str], list[TestVersionQuestion]] = {}
    for row in version.version_questions:
        key = (int(row.section_position or 1), row.section_title or "Main Section")
        by_section.setdefault(key, []).append(row)

    selected: list[TestVersionQuestion] = []
    for key in sorted(by_section.keys()):
        rows = sorted(by_section[key], key=lambda item: (int(item.display_order or 0), int(item.id or 0)))
        if rows and rows[0].section_shuffle_questions:
            randomizer.shuffle(rows)
        requested = int(rows[0].section_questions_per_attempt or 0) if rows else 0
        if requested > 0:
            rows = rows[: min(requested, len(rows))]
        selected.extend(rows)

    requested_total = int(version.questions_per_attempt or 0)
    if requested_total > 0 and len(selected) > requested_total:
        randomizer.shuffle(selected)
        selected = selected[:requested_total]
    selected.sort(key=lambda item: (int(item.section_position or 0), int(item.display_order or 0), int(item.id or 0)))
    return selected


def version_sections_out(version: "TestVersion", selected_rows: list["TestVersionQuestion"]) -> list[TestSectionOut]:
    by_key: dict[tuple[int, str], int] = {}
    selected_ids = {row.id for row in selected_rows}
    for row in version.version_questions:
        if row.id not in selected_ids:
            continue
        key = (int(row.section_position or 1), row.section_title or "Main Section")
        by_key[key] = by_key.get(key, 0) + 1
    output = []
    for index, ((position, title), count) in enumerate(sorted(by_key.items()), start=1):
        output.append(
            TestSectionOut(
                id=-index,
                test_config_id=version.test_config_id,
                title=title,
                position=position,
                questions_per_attempt=count,
                shuffle_questions=False,
                question_count=count,
            )
        )
    return output


def assignment_user_ids(db: Session, assignment: "Assignment") -> set[int]:
    user_ids = {
        recipient.recipient_id
        for recipient in assignment.recipients
        if recipient.recipient_type == AssignmentRecipientType.USER.value
    }
    group_ids = [
        recipient.recipient_id
        for recipient in assignment.recipients
        if recipient.recipient_type == AssignmentRecipientType.GROUP.value
    ]
    if group_ids:
        member_ids = db.scalars(
            select(GroupMembership.user_id).where(GroupMembership.group_id.in_(group_ids))
        ).all()
        user_ids.update(int(item) for item in member_ids)
    return {int(item) for item in user_ids}


def user_can_access_assignment(db: Session, assignment: "Assignment", user: "User") -> bool:
    return user.id in assignment_user_ids(db, assignment)


def assignment_attempts(db: Session, assignment_id: int, user_id: int) -> list["Attempt"]:
    return db.scalars(
        select(Attempt)
        .where(Attempt.assignment_id == assignment_id, Attempt.user_id == user_id)
        .order_by(Attempt.id.asc())
    ).all()


def serialize_assignment_user(db: Session, assignment: "Assignment", user: "User") -> AssignmentUserOut | None:
    config = db.get(TestConfig, assignment.test_config_id)
    if config is None:
        return None
    attempts = assignment_attempts(db, assignment.id, user.id)
    finalized = [item for item in attempts if item.status != AttemptStatus.IN_PROGRESS.value]
    passed = any(item.passed and not item.disqualified and not attempt_is_abandoned(item) for item in finalized)
    deadline_passed = bool(assignment.deadline_at and assignment.deadline_at < dt.datetime.utcnow())
    attempts_used = len(finalized)
    can_start = (
        bool(assignment.is_active)
        and not deadline_passed
        and attempts_used < max(int(assignment.attempts_allowed or 1), 1)
        and (not assignment.pass_required or not passed)
    )
    return AssignmentUserOut(
        id=assignment.id,
        test_config=serialize_test_config(config),
        title=assignment.title,
        deadline_at=assignment.deadline_at,
        attempts_allowed=max(int(assignment.attempts_allowed or 1), 1),
        attempts_used=attempts_used,
        passed=passed,
        required=bool(assignment.required),
        pass_required=bool(assignment.pass_required),
        consume_credits=bool(assignment.consume_credits),
        can_start=can_start,
    )


def current_user_assignments(db: Session, user: "User") -> list[AssignmentUserOut]:
    assignments = db.scalars(
        select(Assignment)
        .where(Assignment.is_active.is_(True))
        .order_by(Assignment.deadline_at.asc().nulls_last(), Assignment.id.desc())
    ).all()
    rows = []
    for assignment in assignments:
        if not user_can_access_assignment(db, assignment, user):
            continue
        item = serialize_assignment_user(db, assignment, user)
        if item is not None:
            rows.append(item)
    return rows


def selected_answer_payload(
    question_type: QuestionType,
    selected_raw: int | list[int] | str,
    options: list[str],
    option_map: list[int],
) -> tuple[dict, list[int], str | None]:
    if question_type == QuestionType.OPEN_QUESTION:
        text_value = str(selected_raw or "") if isinstance(selected_raw, str) else ""
        return {"text": text_value}, [], text_value
    if isinstance(selected_raw, list):
        selected_indices = sorted({int(item) for item in selected_raw if isinstance(item, int) and item >= 0})
    elif isinstance(selected_raw, int) and selected_raw >= 0:
        selected_indices = [selected_raw]
    else:
        selected_indices = []
    selected_original_indices = sorted(
        {
            int(option_map[index])
            for index in selected_indices
            if 0 <= index < len(option_map)
        }
    )
    selected_text = [
        options[index]
        for index in selected_original_indices
        if 0 <= index < len(options)
    ]
    return {
        "display_indices": selected_indices,
        "original_indices": selected_original_indices,
        "text": selected_text,
    }, selected_original_indices, None


def correct_answer_payload(question_type: QuestionType, options: list[str], correct_indices: list[int], accepted_answers: list[str]) -> dict:
    if question_type == QuestionType.OPEN_QUESTION:
        return {"accepted_answers": accepted_answers}
    return {
        "original_indices": correct_indices,
        "text": [options[index] for index in correct_indices if 0 <= index < len(options)],
    }


def save_attempt_answer_row(
    db: Session,
    attempt: "Attempt",
    *,
    question_id: int | None,
    question_version_id: int | None,
    test_version_question_id: int | None,
    section_id: int | None,
    section_title: str,
    section_position: int,
    display_order: int,
    question_text: str,
    question_type: QuestionType,
    selected_payload: dict,
    correct_payload: dict,
    open_answer_text: str | None,
    is_correct: bool,
    awarded_points: int,
    max_points: int,
    time_spent_seconds: int,
) -> None:
    db.add(
        AttemptAnswer(
            attempt_id=attempt.id,
            question_id=question_id,
            question_version_id=question_version_id,
            test_version_question_id=test_version_question_id,
            section_id=section_id,
            section_title=section_title,
            section_position=section_position,
            display_order=display_order,
            question_text=question_text,
            question_type=question_type.value,
            selected_answer_json=json.dumps(selected_payload),
            correct_answer_json=json.dumps(correct_payload),
            open_answer_text=open_answer_text,
            is_correct=is_correct,
            awarded_points=awarded_points,
            max_points=max(max_points, 1),
            time_spent_seconds=max(int(time_spent_seconds or 0), 0),
        )
    )


def first_pass_for_version(db: Session, attempt: "Attempt") -> bool:
    if not attempt.test_version_id:
        return True
    previous_passes = db.scalar(
        select(func.count(Attempt.id)).where(
            Attempt.user_id == attempt.user_id,
            Attempt.test_version_id == attempt.test_version_id,
            Attempt.id != attempt.id,
            Attempt.status != AttemptStatus.IN_PROGRESS.value,
            Attempt.passed.is_(True),
        )
    )
    return int(previous_passes or 0) == 0


def local_xml_name(name: str) -> str:
    return str(name or "").rsplit("}", 1)[-1].lower()


def sanitize_badge_svg_asset(svg: str | None) -> str | None:
    if svg is None:
        return None
    raw = svg.strip()
    if not raw:
        return None
    if len(raw.encode("utf-8")) > 200 * 1024:
        raise HTTPException(status_code=400, detail="Badge SVG must be 200 KB or smaller.")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as error:
        raise HTTPException(status_code=400, detail="Badge SVG is not valid SVG.") from error
    if local_xml_name(root.tag) != "svg":
        raise HTTPException(status_code=400, detail="Badge asset must be an SVG file.")

    ET.register_namespace("", "http://www.w3.org/2000/svg")
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    blocked_tags = {"script", "foreignobject", "iframe", "object", "embed"}

    def clean_node(node):
        for child in list(node):
            if local_xml_name(child.tag) in blocked_tags:
                node.remove(child)
            else:
                clean_node(child)
        for key in list(node.attrib):
            value = str(node.attrib.get(key, "")).strip().lower()
            attr_name = local_xml_name(key)
            if attr_name.startswith("on") or "javascript:" in value or value.startswith("data:text/html"):
                del node.attrib[key]

    clean_node(root)
    return ET.tostring(root, encoding="unicode")


def sanitize_profile_picture_url(value: str | None) -> str | None:
    if value is None:
        return None
    raw = value.strip()
    if not raw:
        return None
    if len(raw) > 500:
        raise HTTPException(status_code=400, detail="Profile picture URL must be 500 characters or shorter.")
    if raw.startswith(PROFILE_PICTURE_WEB_PREFIX):
        path_part = raw.split("?", 1)[0]
        filename = os.path.basename(path_part)
        if not filename or path_part != f"{PROFILE_PICTURE_WEB_PREFIX}{filename}":
            raise HTTPException(status_code=400, detail="Profile picture URL is not valid.")
        return path_part
    parsed = urlsplit(raw)
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise HTTPException(status_code=400, detail="Use an https image URL or leave the profile picture blank.")
    if any(ord(character) < 32 for character in raw):
        raise HTTPException(status_code=400, detail="Profile picture URL contains invalid characters.")
    return raw


def sanitize_public_profile_image_url(value: str | None) -> str | None:
    if value is None:
        return None
    raw = value.strip()
    if not raw:
        return None
    if len(raw) > 800:
        raise HTTPException(status_code=400, detail="Background image URL must be 800 characters or shorter.")
    if raw.startswith(PROFILE_PICTURE_WEB_PREFIX):
        path_part = raw.split("?", 1)[0]
        filename = os.path.basename(path_part)
        if not filename or path_part != f"{PROFILE_PICTURE_WEB_PREFIX}{filename}":
            raise HTTPException(status_code=400, detail="Background image URL is not valid.")
        return path_part
    parsed = urlsplit(raw)
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise HTTPException(status_code=400, detail="Use an https background image URL or leave it blank.")
    if any(ord(character) < 32 for character in raw):
        raise HTTPException(status_code=400, detail="Background image URL contains invalid characters.")
    return raw


def sanitize_public_accent_color(value: str | None) -> str | None:
    return sanitize_public_color(value, "Accent color")


def sanitize_public_color(value: str | None, label: str) -> str | None:
    if value is None:
        return None
    raw = value.strip()
    if not raw:
        return None
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", raw):
        raise HTTPException(status_code=400, detail=f"{label} must use #RRGGBB format.")
    return raw.lower()


def sanitize_public_profile_int(value: int | None, label: str, minimum: int, maximum: int) -> int | None:
    if value is None:
        return None
    clean = int(value)
    if clean < minimum or clean > maximum:
        raise HTTPException(status_code=400, detail=f"{label} must be between {minimum} and {maximum}.")
    return clean


def sanitize_public_avatar_shape(value: str | None) -> str:
    if value is None:
        return PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE
    clean = value.strip().lower()
    if not clean:
        return PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE
    if clean not in PUBLIC_PROFILE_AVATAR_SHAPES:
        raise HTTPException(status_code=400, detail="Avatar shape is not valid.")
    return clean


def sanitize_public_animation_style(value: str | None) -> str:
    if value is None:
        return PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE
    clean = value.strip().lower()
    if not clean:
        return PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE
    if clean not in PUBLIC_PROFILE_ANIMATION_STYLES:
        raise HTTPException(status_code=400, detail="Animation style is not valid.")
    return clean


def sanitize_public_section_order(value: str | None) -> str:
    if value is None:
        return PUBLIC_PROFILE_DEFAULT_SECTION_ORDER
    result: list[str] = []
    for key in value.split(","):
        clean = key.strip().lower()
        if clean not in PUBLIC_PROFILE_SECTION_KEYS:
            continue
        expanded = PUBLIC_PROFILE_SCORE_SECTION_KEYS if clean == "stats" else (clean,)
        for section_key in expanded:
            if section_key not in result:
                result.append(section_key)
    for key in PUBLIC_PROFILE_DEFAULT_SECTION_ORDER.split(","):
        if key not in result:
            result.append(key)
    return ",".join(result)


def sanitize_public_section_layout(value: str | None) -> str:
    if value is None:
        return PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT
    raw = value.strip()
    if not raw:
        return PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT
    if len(raw) > 1400:
        raise HTTPException(status_code=400, detail="Profile section layout is too large.")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Profile section layout is not valid JSON.") from exc
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Profile section layout is not valid.")

    clean_layout: dict[str, dict[str, str]] = {}
    legacy_stats_layout = data.get("stats") if isinstance(data.get("stats"), dict) else {}
    for key in PUBLIC_PROFILE_DEFAULT_SECTION_ORDER.split(","):
        defaults = PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT_MAP[key]
        item = data.get(key)
        if not isinstance(item, dict):
            item = legacy_stats_layout if key in PUBLIC_PROFILE_SCORE_SECTION_KEYS else {}
        width = str(item.get("width") or defaults["width"]).strip().lower()
        density = str(item.get("density") or defaults["density"]).strip().lower()
        align = str(item.get("align") or defaults["align"]).strip().lower()
        clean_layout[key] = {
            "width": width if width in PUBLIC_PROFILE_LAYOUT_WIDTHS else defaults["width"],
            "density": density if density in PUBLIC_PROFILE_LAYOUT_DENSITIES else defaults["density"],
            "align": align if align in PUBLIC_PROFILE_LAYOUT_ALIGNS else defaults["align"],
        }
    return json.dumps(clean_layout, separators=(",", ":"))


def clean_public_text(value: str | None) -> str | None:
    if value is None:
        return None
    clean = re.sub(r"\s+", " ", value.strip())
    return clean or None


def local_profile_picture_path(value: str | None) -> str | None:
    if not value or not value.startswith(PROFILE_PICTURE_WEB_PREFIX):
        return None
    filename = os.path.basename(value.split("?", 1)[0])
    if not filename:
        return None
    directory = os.path.abspath(PROFILE_PICTURE_DIR)
    path = os.path.abspath(os.path.join(directory, filename))
    if not path.startswith(f"{directory}{os.sep}"):
        return None
    return path


def servable_profile_image_url(value: str | None) -> str | None:
    if not value:
        return None
    path = local_profile_picture_path(value)
    if path and not os.path.exists(path):
        return None
    return value


def remove_local_profile_picture(value: str | None) -> None:
    path = local_profile_picture_path(value)
    if not path or not os.path.exists(path):
        return
    try:
        os.remove(path)
    except OSError:
        pass


def validate_profile_picture_upload(content: bytes, content_type: str) -> str:
    media_type = content_type.split(";", 1)[0].strip().lower()
    extension = PROFILE_PICTURE_CONTENT_TYPES.get(media_type)
    if not extension:
        raise HTTPException(status_code=400, detail="Upload a PNG, JPG, or WebP profile image.")
    if not content:
        raise HTTPException(status_code=400, detail="Profile image file is empty.")
    if len(content) > PROFILE_PICTURE_MAX_BYTES:
        raise HTTPException(status_code=400, detail="Profile image must be 2 MB or smaller.")
    if extension == "png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(status_code=400, detail="Profile image is not a valid PNG file.")
    if extension == "jpg" and not content.startswith(b"\xff\xd8\xff"):
        raise HTTPException(status_code=400, detail="Profile image is not a valid JPG file.")
    if extension == "webp" and not (content.startswith(b"RIFF") and content[8:12] == b"WEBP"):
        raise HTTPException(status_code=400, detail="Profile image is not a valid WebP file.")
    return extension


def slugify(value: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", str(value or "").strip().lower()).strip("-")
    return base[:180] or f"course-{secrets.token_hex(4)}"


def unique_course_slug(db: Session, title: str, existing_id: int | None = None) -> str:
    base = slugify(title)
    candidate = base
    index = 2
    while True:
        existing = db.scalar(select(Course).where(Course.slug == candidate))
        if existing is None or (existing_id is not None and existing.id == existing_id):
            return candidate
        candidate = f"{base}-{index}"
        index += 1


def validate_web_or_relative_url(value: str | None, *, allow_blank: bool = True) -> str | None:
    raw = str(value or "").strip()
    if not raw:
        if allow_blank:
            return None
        raise HTTPException(status_code=400, detail="URL is required.")
    if len(raw) > 1000:
        raise HTTPException(status_code=400, detail="URL must be 1000 characters or shorter.")
    if any(ord(character) < 32 for character in raw):
        raise HTTPException(status_code=400, detail="URL contains invalid characters.")
    if raw.startswith("/static/uploads/"):
        return raw
    parsed = urlsplit(raw)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(status_code=400, detail="Use an http/https URL or an uploaded platform asset.")
    return raw


class RichTextSanitizer(HTMLParser):
    allowed_tags = {
        "p",
        "br",
        "strong",
        "b",
        "em",
        "i",
        "u",
        "s",
        "ul",
        "ol",
        "li",
        "blockquote",
        "pre",
        "code",
        "h2",
        "h3",
        "h4",
        "a",
        "img",
        "table",
        "thead",
        "tbody",
        "tr",
        "th",
        "td",
    }
    allowed_attrs = {
        "a": {"href", "title", "target", "rel"},
        "img": {"src", "alt", "title"},
        "th": {"colspan", "rowspan"},
        "td": {"colspan", "rowspan"},
    }
    self_closing = {"br", "img"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip_depth = 0

    @staticmethod
    def escape(value: str) -> str:
        return (
            str(value)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in {"script", "style", "iframe", "object", "embed"}:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if tag not in self.allowed_tags:
            return
        clean_attrs = []
        for key, value in attrs:
            key = key.lower()
            if key.startswith("on") or key not in self.allowed_attrs.get(tag, set()):
                continue
            raw_value = str(value or "").strip()
            if key in {"href", "src"}:
                try:
                    raw_value = validate_web_or_relative_url(raw_value, allow_blank=False) or ""
                except HTTPException:
                    continue
            if tag == "a" and key == "target" and raw_value != "_blank":
                continue
            clean_attrs.append(f'{key}="{self.escape(raw_value)}"')
        if tag == "a" and any(item.startswith('target="_blank"') for item in clean_attrs):
            clean_attrs.append('rel="noopener noreferrer"')
        attr_text = f" {' '.join(clean_attrs)}" if clean_attrs else ""
        self.parts.append(f"<{tag}{attr_text}>")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"script", "style", "iframe", "object", "embed"} and self.skip_depth:
            self.skip_depth -= 1
            return
        if self.skip_depth:
            return
        if tag in self.allowed_tags and tag not in self.self_closing:
            self.parts.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if self.skip_depth:
            return
        self.parts.append(self.escape(data))


def sanitize_rich_text_html(value: str | None) -> str:
    raw = str(value or "").strip()
    if len(raw.encode("utf-8")) > 500 * 1024:
        raise HTTPException(status_code=400, detail="Rich text block must be 500 KB or smaller.")
    parser = RichTextSanitizer()
    parser.feed(raw)
    parser.close()
    return "".join(parser.parts)


def parse_json_object(value: str | None) -> dict:
    if not value:
        return {}
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def parse_json_list(value: str | None) -> list:
    if not value:
        return []
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def clean_text_list(items: list[str] | None, *, max_items: int = 40, max_len: int = 160) -> list[str]:
    output: list[str] = []
    seen: set[str] = set()
    for item in items or []:
        value = str(item or "").strip()
        if not value:
            continue
        value = value[:max_len]
        key = value.lower()
        if key in seen:
            continue
        seen.add(key)
        output.append(value)
        if len(output) >= max_items:
            break
    return output


def split_minio_endpoint(value: str, default_secure: bool) -> tuple[str, bool]:
    endpoint = (value or "").strip().rstrip("/")
    secure = default_secure
    if endpoint.startswith("http://"):
        endpoint = endpoint.removeprefix("http://")
        secure = False
    elif endpoint.startswith("https://"):
        endpoint = endpoint.removeprefix("https://")
        secure = True
    return endpoint, secure


def minio_env_configured() -> bool:
    return bool(MINIO_ENDPOINT and MINIO_ACCESS_KEY and MINIO_SECRET_KEY)


def make_minio_client(*, public_endpoint: bool = False) -> "Minio":
    if not minio_env_configured():
        raise HTTPException(status_code=500, detail="MinIO is not configured.")
    if Minio is None:
        raise HTTPException(status_code=500, detail="MinIO dependency is not installed.")
    endpoint_source = MINIO_PUBLIC_ENDPOINT if public_endpoint and MINIO_PUBLIC_ENDPOINT else MINIO_ENDPOINT
    endpoint, secure = split_minio_endpoint(endpoint_source, MINIO_SECURE)
    if not endpoint:
        raise HTTPException(status_code=500, detail="MinIO endpoint is not configured.")
    return Minio(endpoint, access_key=MINIO_ACCESS_KEY, secret_key=MINIO_SECRET_KEY, secure=secure)


def ensure_minio_bucket(client: "Minio") -> None:
    try:
        if not client.bucket_exists(LEARNING_ASSET_BUCKET):
            client.make_bucket(LEARNING_ASSET_BUCKET)
    except S3Error as exc:
        raise HTTPException(status_code=503, detail=f"MinIO bucket is not available: {exc}") from exc


def validate_learning_asset_upload(content: bytes, content_type: str) -> str:
    media_type = content_type.split(";", 1)[0].strip().lower()
    if media_type not in ALLOWED_LEARNING_ASSET_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported learning asset type.")
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > LEARNING_ASSET_MAX_BYTES:
        raise HTTPException(status_code=400, detail="Uploaded file is too large.")
    return media_type


def validate_learning_asset_metadata(content_type: str, size_bytes: int | None) -> str:
    media_type = content_type.split(";", 1)[0].strip().lower()
    if media_type not in ALLOWED_LEARNING_ASSET_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported learning asset type.")
    if size_bytes is not None and (size_bytes <= 0 or size_bytes > LEARNING_ASSET_MAX_BYTES):
        raise HTTPException(status_code=400, detail="Uploaded file size is not valid.")
    return media_type


def local_learning_asset_path(object_key: str) -> str:
    directory = os.path.abspath(LEARNING_ASSET_DIR)
    path = os.path.abspath(os.path.join(directory, object_key.replace("/", os.sep)))
    if not path.startswith(f"{directory}{os.sep}"):
        raise HTTPException(status_code=400, detail="Asset path is not valid.")
    return path


def save_learning_asset(
    db: Session,
    *,
    content: bytes,
    filename: str,
    content_type: str,
    owner_user_id: int | None,
) -> Asset:
    media_type = validate_learning_asset_upload(content, content_type)
    clean_filename = os.path.basename(filename or "asset").replace("\\", "").replace("/", "")[:180] or "asset"
    extension = os.path.splitext(clean_filename)[1].lower()
    object_key = f"{dt.datetime.utcnow():%Y/%m}/{uuid.uuid4().hex}{extension}"
    storage_backend = "local"
    public_url = f"{LEARNING_ASSET_WEB_PREFIX}{object_key}"
    if minio_env_configured():
        client = make_minio_client()
        ensure_minio_bucket(client)
        try:
            client.put_object(
                LEARNING_ASSET_BUCKET,
                object_key,
                io.BytesIO(content),
                length=len(content),
                content_type=media_type,
            )
        except S3Error as exc:
            raise HTTPException(status_code=503, detail=f"MinIO upload failed: {exc}") from exc
        storage_backend = "minio"
        public_url = None
    else:
        path = local_learning_asset_path(object_key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(content)
    asset = Asset(
        owner_user_id=owner_user_id,
        filename=clean_filename,
        object_key=object_key,
        content_type=media_type,
        size_bytes=len(content),
        storage_backend=storage_backend,
        public_url=public_url,
    )
    db.add(asset)
    db.flush()
    return asset


def create_minio_presigned_asset(
    db: Session,
    *,
    filename: str,
    content_type: str,
    size_bytes: int,
    owner_user_id: int | None,
) -> tuple[Asset, str]:
    media_type = validate_learning_asset_metadata(content_type, size_bytes)
    clean_filename = os.path.basename(filename or "asset").replace("\\", "").replace("/", "")[:180] or "asset"
    extension = os.path.splitext(clean_filename)[1].lower()
    object_key = f"{dt.datetime.utcnow():%Y/%m}/{uuid.uuid4().hex}{extension}"
    upload_client = make_minio_client()
    ensure_minio_bucket(upload_client)
    signing_client = make_minio_client(public_endpoint=True)
    try:
        upload_url = signing_client.presigned_put_object(
            LEARNING_ASSET_BUCKET,
            object_key,
            expires=dt.timedelta(seconds=MINIO_SIGNED_URL_SECONDS),
        )
    except S3Error as exc:
        raise HTTPException(status_code=503, detail=f"MinIO signed upload URL failed: {exc}") from exc
    asset = Asset(
        owner_user_id=owner_user_id,
        filename=clean_filename,
        object_key=object_key,
        content_type=media_type,
        size_bytes=size_bytes,
        storage_backend="minio",
        public_url=None,
    )
    db.add(asset)
    db.flush()
    return asset, upload_url


def minio_asset_url(asset: Asset) -> str | None:
    if not minio_env_configured():
        return None
    signing_client = make_minio_client(public_endpoint=True)
    try:
        return signing_client.presigned_get_object(
            LEARNING_ASSET_BUCKET,
            asset.object_key,
            expires=dt.timedelta(seconds=MINIO_SIGNED_URL_SECONDS),
        )
    except S3Error as exc:
        raise HTTPException(status_code=503, detail=f"MinIO signed asset URL failed: {exc}") from exc


def asset_url(asset: Asset | None) -> str | None:
    if asset is None:
        return None
    if asset.public_url:
        return asset.public_url
    if asset.storage_backend == "local":
        return f"{LEARNING_ASSET_WEB_PREFIX}{asset.object_key}"
    if asset.storage_backend == "minio":
        return minio_asset_url(asset)
    return None


def default_badge_svg(title: str, percent: float) -> str:
    safe_title = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="320" height="120" viewBox="0 0 320 120">'
        '<rect width="320" height="120" rx="8" fill="#0f766e"/>'
        '<circle cx="62" cy="60" r="34" fill="#f8fafc" opacity=".95"/>'
        '<path d="M48 62l9 9 20-25" fill="none" stroke="#0f766e" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<text x="112" y="50" font-family="Arial, sans-serif" font-size="19" font-weight="700" fill="#f8fafc">{safe_title[:22]}</text>'
        f'<text x="112" y="78" font-family="Arial, sans-serif" font-size="15" fill="#d9fffb">First pass | {percent:.0f}%</text>'
        "</svg>"
    )


def issue_awards_for_attempt(db: Session, attempt: "Attempt", user: "User", config: "TestConfig", version: "TestVersion | None", success_percent: float) -> None:
    if not attempt.passed or attempt.disqualified or version is None:
        return
    title = f"{version.topic_name} - {version.level_name}"
    existing_types = {
        row.award_type
        for row in db.scalars(select(Award).where(Award.attempt_id == attempt.id)).all()
    }
    if version.certificate_enabled and AwardType.CERTIFICATE.value not in existing_types:
        db.add(
            Award(
                user_id=user.id,
                attempt_id=attempt.id,
                test_config_id=config.id,
                test_version_id=version.id,
                award_type=AwardType.CERTIFICATE.value,
                title=f"Certificate: {title}",
                public_visible=bool(user.show_public_awards),
            )
        )
    if (
        version.badge_enabled
        and success_percent >= float(version.badge_threshold_percent or 90.0)
        and first_pass_for_version(db, attempt)
        and AwardType.BADGE.value not in existing_types
    ):
        db.add(
            Award(
                user_id=user.id,
                attempt_id=attempt.id,
                test_config_id=config.id,
                test_version_id=version.id,
                award_type=AwardType.BADGE.value,
                title=f"Badge: {title}",
                public_visible=bool(user.show_public_awards),
                asset_svg=version.badge_asset or default_badge_svg(title, success_percent),
            )
        )


def parse_answer_json(value: str) -> dict:
    try:
        data = json.loads(value or "{}")
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def review_visibility(version: "TestVersion | None") -> dict[str, bool]:
    if version is None:
        return {
            "section_breakdown": True,
            "wrong_answers": True,
            "correct_answers": False,
            "open_answers": False,
            "time_spent": False,
        }
    return {
        "section_breakdown": bool(version.review_show_section_breakdown),
        "wrong_answers": bool(version.review_show_wrong_answers),
        "correct_answers": bool(version.review_show_correct_answers),
        "open_answers": bool(version.review_show_open_answers),
        "time_spent": bool(version.review_show_time_spent),
    }


def serialize_attempt_answer(answer: "AttemptAnswer", visibility: dict[str, bool]) -> AttemptReviewAnswerOut:
    selected_answer = parse_answer_json(answer.selected_answer_json)
    correct_answer = parse_answer_json(answer.correct_answer_json) if visibility.get("correct_answers") else None
    open_text = answer.open_answer_text if visibility.get("open_answers") else None
    return AttemptReviewAnswerOut(
        question_id=answer.question_id,
        question_version_id=answer.question_version_id,
        display_order=answer.display_order,
        section_title=answer.section_title,
        question_text=answer.question_text,
        question_type=parse_question_type(answer.question_type),
        selected_answer=selected_answer,
        correct_answer=correct_answer,
        open_answer_text=open_text,
        is_correct=bool(answer.is_correct),
        awarded_points=int(answer.awarded_points or 0),
        max_points=max(int(answer.max_points or 1), 1),
        time_spent_seconds=int(answer.time_spent_seconds or 0) if visibility.get("time_spent") else None,
    )


def build_attempt_review(db: Session, attempt: "Attempt") -> AttemptReviewOut:
    version = db.get(TestVersion, attempt.test_version_id) if attempt.test_version_id else None
    visibility = review_visibility(version)
    max_score = question_max_score(attempt)
    answers = db.scalars(
        select(AttemptAnswer)
        .where(AttemptAnswer.attempt_id == attempt.id)
        .order_by(AttemptAnswer.section_position.asc(), AttemptAnswer.display_order.asc(), AttemptAnswer.id.asc())
    ).all()
    if not answers:
        return AttemptReviewOut(
            attempt_id=attempt.id,
            summary_only=True,
            passed=bool(attempt.passed),
            score=int(attempt.score or 0),
            max_score=max_score,
            success_percent=round((int(attempt.score or 0) / max_score) * 100, 2),
            started_at=attempt.started_at,
            ended_at=attempt.ended_at,
            sections=[],
            wrong_answers=[],
            answers=[],
            visibility=visibility,
        )

    sections = []
    if visibility.get("section_breakdown"):
        grouped: dict[str, list[AttemptAnswer]] = {}
        for answer in answers:
            grouped.setdefault(answer.section_title or "Main Section", []).append(answer)
        for title, rows in grouped.items():
            sections.append(
                AttemptReviewSectionOut(
                    title=title,
                    answered=len([row for row in rows if parse_answer_json(row.selected_answer_json)]),
                    total=len(rows),
                    score=sum(int(row.awarded_points or 0) for row in rows),
                    max_score=sum(max(int(row.max_points or 1), 1) for row in rows),
                    correct=len([row for row in rows if row.is_correct]),
                )
            )

    answer_rows = [serialize_attempt_answer(row, visibility) for row in answers]
    wrong_rows = [row for row in answer_rows if not row.is_correct] if visibility.get("wrong_answers") else []
    return AttemptReviewOut(
        attempt_id=attempt.id,
        summary_only=False,
        passed=bool(attempt.passed),
        score=int(attempt.score or 0),
        max_score=max_score,
        success_percent=round((int(attempt.score or 0) / max_score) * 100, 2),
        started_at=attempt.started_at,
        ended_at=attempt.ended_at,
        sections=sections,
        wrong_answers=wrong_rows,
        answers=answer_rows,
        visibility=visibility,
    )


def send_pass_notification_email(to_email: str, username: str, topic_name: str, level_name: str, score_text: str):
    if not SMTP_HOST or not SMTP_USERNAME or not SMTP_PASSWORD:
        return

    message = EmailMessage()
    message["Subject"] = "Test Passed Successfully"
    message["From"] = SMTP_SENDER
    message["To"] = to_email
    message.set_content(
        "Congratulations!\n\n"
        f"User: {username}\n"
        f"Topic: {topic_name}\n"
        f"Level: {level_name}\n"
        f"Score: {score_text}\n\n"
        "You have successfully passed the test."
    )

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as smtp:
            smtp.starttls()
            smtp.login(SMTP_USERNAME, SMTP_PASSWORD)
            smtp.send_message(message)
    except Exception:
        # Notification errors should not break main test flow.
        return


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class BootstrapSuperAdminIn(BaseModel):
    username: str = Field(min_length=3, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class AccessGrantOut(BaseModel):
    id: int
    user_id: int
    username: str | None = None
    permission: str
    scope_type: AccessScopeType
    scope_id: int | None = None
    granted_by_id: int | None = None
    expires_at: dt.datetime | None = None
    created_at: dt.datetime


class AccessGrantCreateIn(BaseModel):
    user_id: int
    permission: str = Field(min_length=1, max_length=80)
    scope_type: AccessScopeType
    scope_id: int | None = None
    expires_at: dt.datetime | None = None


class AccessRequestCreateIn(BaseModel):
    target_user_id: int | None = None
    permissions: list[str] = Field(default_factory=list, min_length=1, max_length=20)
    scope_type: AccessScopeType
    scope_id: int | None = None
    reason: str = Field(default="", max_length=2000)


class AccessRequestReviewIn(BaseModel):
    approved: bool
    decision_note: str = Field(default="", max_length=2000)


class AccessRequestOut(BaseModel):
    id: int
    requester_id: int
    requester_username: str | None = None
    target_user_id: int
    target_username: str | None = None
    permissions: list[str]
    scope_type: AccessScopeType
    scope_id: int | None = None
    reason: str = ""
    status: AccessRequestStatus
    reviewed_by_id: int | None = None
    decision_note: str = ""
    created_at: dt.datetime
    reviewed_at: dt.datetime | None = None


class OfficialContentIn(BaseModel):
    official: bool = True


class ApprovalDecisionIn(BaseModel):
    approved: bool
    decision_note: str = Field(default="", max_length=2000)


class UserCreateIn(BaseModel):
    username: str = Field(min_length=3, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.USER
    credits: int = Field(default=0, ge=0)


class UserOut(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: UserRole
    credits: int
    is_active: bool
    profile_public: bool = False
    profile_picture_url: str | None = None
    show_public_awards: bool = False
    public_profile_headline: str | None = None
    public_profile_bio: str | None = None
    public_profile_background_url: str | None = None
    public_profile_page_background_url: str | None = None
    public_profile_accent_color: str | None = None
    public_profile_page_background_color: str | None = None
    public_profile_panel_color: str | None = None
    public_profile_text_color: str | None = None
    public_profile_muted_color: str | None = None
    public_profile_border_color: str | None = None
    public_profile_success_color: str | None = None
    public_profile_failure_color: str | None = None
    public_profile_warning_color: str | None = None
    public_profile_banner_overlay_color: str | None = None
    public_profile_panel_opacity: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_panel_opacity"]
    public_profile_block_opacity: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_block_opacity"]
    public_profile_background_dim: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_background_dim"]
    public_profile_background_blur: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_background_blur"]
    public_profile_banner_height: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_height"]
    public_profile_banner_opacity: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_opacity"]
    public_profile_banner_depth: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_depth"]
    public_profile_card_radius: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_card_radius"]
    public_profile_content_width: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_content_width"]
    public_profile_section_gap: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_section_gap"]
    public_profile_avatar_shape: str = PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE
    public_profile_animation_style: str = PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE
    public_profile_section_order: str = PUBLIC_PROFILE_DEFAULT_SECTION_ORDER
    public_profile_section_layout: str = PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT
    public_profile_show_avatar: bool = True
    public_profile_show_banner: bool = True
    public_profile_show_bio: bool = True
    public_profile_show_stats: bool = True
    public_profile_show_score: bool = True
    public_profile_show_outcomes: bool = True
    public_profile_show_totals: bool = True
    public_profile_show_topics: bool = True
    public_profile_show_recent: bool = True
    public_profile_recent_attempts_limit: int = PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT
    public_profile_show_weekly: bool = True
    public_profile_show_email: bool = False
    public_profile_show_role: bool = True
    access_grants: list[AccessGrantOut] = Field(default_factory=list)
    site_permissions: list[str] = Field(default_factory=list)
    can_create_courses: bool = True
    can_create_assessments: bool = True
    can_use_studio: bool = False


class CreditUpdateIn(BaseModel):
    credits_to_add: int = Field(ge=1)


class TestConfigCreateIn(BaseModel):
    topic_name: str = Field(min_length=1, max_length=120)
    level_name: str = Field(min_length=1, max_length=120)
    duration_seconds: int = Field(ge=30, le=14_400)
    passing_percent: float = Field(ge=1, le=100)
    questions_per_attempt: int = Field(default=0, ge=0, le=500)
    shuffle_options: bool = True
    max_cheat_violations: int = Field(default=MAX_CHEAT_VIOLATIONS, ge=1, le=20)
    is_active: bool = True
    status: TestConfigStatus = TestConfigStatus.DRAFT
    review_show_section_breakdown: bool = True
    review_show_wrong_answers: bool = True
    review_show_correct_answers: bool = True
    review_show_open_answers: bool = True
    review_show_time_spent: bool = True
    certificate_enabled: bool = False
    badge_enabled: bool = False
    badge_threshold_percent: float = Field(default=90.0, ge=1, le=100)
    badge_asset: str | None = None
    assessment_visibility: AssessmentVisibility = AssessmentVisibility.PUBLIC


class TestConfigOut(BaseModel):
    id: int
    topic_name: str
    level_name: str
    duration_seconds: int
    passing_percent: float
    questions_per_attempt: int
    shuffle_options: bool
    max_cheat_violations: int
    is_active: bool
    status: TestConfigStatus = TestConfigStatus.ACTIVE
    published_version_id: int | None = None
    published_version_number: int | None = None
    question_count: int
    section_count: int = 0
    review_show_section_breakdown: bool = True
    review_show_wrong_answers: bool = True
    review_show_correct_answers: bool = True
    review_show_open_answers: bool = True
    review_show_time_spent: bool = True
    certificate_enabled: bool = False
    badge_enabled: bool = False
    badge_threshold_percent: float = 90.0
    badge_asset: str | None = None
    assessment_visibility: AssessmentVisibility = AssessmentVisibility.PUBLIC
    created_by_id: int | None = None
    created_by_username: str | None = None
    content_origin: ContentOrigin = ContentOrigin.OFFICIAL
    approval_status: ContentApprovalStatus = ContentApprovalStatus.DRAFT
    official: bool = False
    official_verified_by_id: int | None = None
    official_verified_at: dt.datetime | None = None


class QuestionCreateIn(BaseModel):
    test_config_id: int
    section_id: int | None = None
    question_text: str = Field(min_length=5)
    question_type: QuestionType = QuestionType.ONE_ANSWER
    options: list[str] = Field(default_factory=list, max_length=10)
    correct_indices: list[int] = Field(default_factory=list)
    accepted_answers: list[str] = Field(default_factory=list, max_length=10)
    points: int = Field(default=1, ge=1, le=100)


class QuestionPublicOut(BaseModel):
    id: int
    section_id: int | None = None
    section_title: str | None = None
    question_text: str
    question_type: QuestionType
    points: int
    options: list[str]


class QuestionAdminOut(QuestionPublicOut):
    test_config_id: int
    correct_index: int
    correct_indices: list[int]
    accepted_answers: list[str]


class TestSectionCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    questions_per_attempt: int = Field(default=0, ge=0, le=500)
    shuffle_questions: bool = True
    position: int | None = Field(default=None, ge=1, le=1000)


class TestSectionUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    questions_per_attempt: int | None = Field(default=None, ge=0, le=500)
    shuffle_questions: bool | None = None
    position: int | None = Field(default=None, ge=1, le=1000)


class TestSectionOut(BaseModel):
    id: int
    test_config_id: int
    title: str
    position: int
    questions_per_attempt: int
    shuffle_questions: bool
    question_count: int


class TestStartOut(BaseModel):
    attempt_id: int
    duration_seconds: int
    passing_percent: float
    remaining_credits: int
    max_cheat_violations: int
    questions: list[QuestionPublicOut]
    sections: list[TestSectionOut] = Field(default_factory=list)
    assignment_id: int | None = None


class SubmitAttemptIn(BaseModel):
    answers: dict[int, int | list[int] | str]
    time_spent_seconds: dict[int, int] = Field(default_factory=dict)


class AbandonAttemptIn(BaseModel):
    reason: str = Field(default="learner_abandoned", max_length=120)
    time_spent_seconds: dict[int, int] = Field(default_factory=dict)


class SubmitAttemptOut(BaseModel):
    attempt_id: int
    passed: bool
    score: int
    total_questions: int
    max_score: int
    success_percent: float
    remaining_credits: int
    disqualified: bool = False
    abandoned: bool = False
    review_available: bool = True


class CheatViolationIn(BaseModel):
    reason: str = Field(default="focus_lost", max_length=120)


class CheatViolationOut(BaseModel):
    attempt_id: int
    violations: int
    max_violations: int
    failed: bool
    result: SubmitAttemptOut | None = None


class AwardOut(BaseModel):
    id: int
    award_type: AwardType
    title: str
    test_config_id: int | None = None
    test_version_id: int | None = None
    attempt_id: int | None = None
    course_id: int | None = None
    public_visible: bool
    asset_svg: str | None = None
    issued_at: dt.datetime


class ProfileStatsOut(BaseModel):
    user: UserOut
    tests_done: int
    passed_tests: int
    failed_tests: int
    disqualified_tests: int = 0
    abandoned_tests: int = 0
    success_rate_percent: float
    awards: list[AwardOut] = Field(default_factory=list)


class AccountSettingsOut(BaseModel):
    profile_public: bool = False
    profile_picture_url: str | None = None
    show_public_awards: bool = False
    public_profile_headline: str | None = None
    public_profile_bio: str | None = None
    public_profile_background_url: str | None = None
    public_profile_page_background_url: str | None = None
    public_profile_accent_color: str | None = None
    public_profile_page_background_color: str | None = None
    public_profile_panel_color: str | None = None
    public_profile_text_color: str | None = None
    public_profile_muted_color: str | None = None
    public_profile_border_color: str | None = None
    public_profile_success_color: str | None = None
    public_profile_failure_color: str | None = None
    public_profile_warning_color: str | None = None
    public_profile_banner_overlay_color: str | None = None
    public_profile_panel_opacity: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_panel_opacity"]
    public_profile_block_opacity: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_block_opacity"]
    public_profile_background_dim: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_background_dim"]
    public_profile_background_blur: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_background_blur"]
    public_profile_banner_height: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_height"]
    public_profile_banner_opacity: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_opacity"]
    public_profile_banner_depth: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_depth"]
    public_profile_card_radius: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_card_radius"]
    public_profile_content_width: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_content_width"]
    public_profile_section_gap: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_section_gap"]
    public_profile_avatar_shape: str = PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE
    public_profile_animation_style: str = PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE
    public_profile_section_order: str = PUBLIC_PROFILE_DEFAULT_SECTION_ORDER
    public_profile_section_layout: str = PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT
    public_profile_show_avatar: bool = True
    public_profile_show_banner: bool = True
    public_profile_show_bio: bool = True
    public_profile_show_stats: bool = True
    public_profile_show_score: bool = True
    public_profile_show_outcomes: bool = True
    public_profile_show_totals: bool = True
    public_profile_show_topics: bool = True
    public_profile_show_recent: bool = True
    public_profile_recent_attempts_limit: int = PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT
    public_profile_show_weekly: bool = True
    public_profile_show_email: bool = False
    public_profile_show_role: bool = True


class AccountSettingsIn(BaseModel):
    profile_public: bool | None = None
    profile_picture_url: str | None = Field(default=None, max_length=500)
    show_public_awards: bool | None = None
    public_profile_headline: str | None = Field(default=None, max_length=160)
    public_profile_bio: str | None = Field(default=None, max_length=700)
    public_profile_background_url: str | None = Field(default=None, max_length=800)
    public_profile_page_background_url: str | None = Field(default=None, max_length=800)
    public_profile_accent_color: str | None = Field(default=None, max_length=20)
    public_profile_page_background_color: str | None = Field(default=None, max_length=20)
    public_profile_panel_color: str | None = Field(default=None, max_length=20)
    public_profile_text_color: str | None = Field(default=None, max_length=20)
    public_profile_muted_color: str | None = Field(default=None, max_length=20)
    public_profile_border_color: str | None = Field(default=None, max_length=20)
    public_profile_success_color: str | None = Field(default=None, max_length=20)
    public_profile_failure_color: str | None = Field(default=None, max_length=20)
    public_profile_warning_color: str | None = Field(default=None, max_length=20)
    public_profile_banner_overlay_color: str | None = Field(default=None, max_length=20)
    public_profile_panel_opacity: int | None = Field(default=None, ge=55, le=100)
    public_profile_block_opacity: int | None = Field(default=None, ge=20, le=100)
    public_profile_background_dim: int | None = Field(default=None, ge=0, le=90)
    public_profile_background_blur: int | None = Field(default=None, ge=0, le=20)
    public_profile_banner_height: int | None = Field(default=None, ge=80, le=320)
    public_profile_banner_opacity: int | None = Field(default=None, ge=0, le=100)
    public_profile_banner_depth: int | None = Field(default=None, ge=120, le=900)
    public_profile_card_radius: int | None = Field(default=None, ge=0, le=20)
    public_profile_content_width: int | None = Field(default=None, ge=760, le=1400)
    public_profile_section_gap: int | None = Field(default=None, ge=8, le=32)
    public_profile_avatar_shape: str | None = Field(default=None, max_length=20)
    public_profile_animation_style: str | None = Field(default=None, max_length=20)
    public_profile_section_order: str | None = Field(default=None, max_length=240)
    public_profile_section_layout: str | None = Field(default=None, max_length=1400)
    public_profile_show_avatar: bool | None = None
    public_profile_show_banner: bool | None = None
    public_profile_show_bio: bool | None = None
    public_profile_show_stats: bool | None = None
    public_profile_show_score: bool | None = None
    public_profile_show_outcomes: bool | None = None
    public_profile_show_totals: bool | None = None
    public_profile_show_topics: bool | None = None
    public_profile_show_recent: bool | None = None
    public_profile_recent_attempts_limit: int | None = Field(default=None, ge=1, le=PUBLIC_PROFILE_RECENT_ATTEMPTS_MAX)
    public_profile_show_weekly: bool | None = None
    public_profile_show_email: bool | None = None
    public_profile_show_role: bool | None = None


class PublicProfileTopicStatOut(BaseModel):
    topic_name: str
    attempts: int
    passed: int
    failed: int
    disqualified: int
    abandoned: int = 0
    avg_score_percent: float
    best_score_percent: float
    latest_score_percent: float
    last_attempt_at: dt.datetime | None = None


class PublicProfileRecentResultOut(BaseModel):
    topic_name: str
    level_name: str
    success_percent: float
    passed: bool
    disqualified: bool
    abandoned: bool = False
    ended_at: dt.datetime | None = None


class PublicProfileWeekOut(BaseModel):
    date: str
    attempts: int
    passed: int
    failed: int
    disqualified: int
    abandoned: int = 0
    avg_score_percent: float


class PublicProfileOut(BaseModel):
    username: str
    email: EmailStr | None = None
    role: UserRole | None = None
    profile_picture_url: str | None = None
    profile_public: bool
    message: str | None = None
    show_public_awards: bool = False
    public_profile_headline: str | None = None
    public_profile_bio: str | None = None
    public_profile_background_url: str | None = None
    public_profile_page_background_url: str | None = None
    public_profile_accent_color: str | None = None
    public_profile_page_background_color: str | None = None
    public_profile_panel_color: str | None = None
    public_profile_text_color: str | None = None
    public_profile_muted_color: str | None = None
    public_profile_border_color: str | None = None
    public_profile_success_color: str | None = None
    public_profile_failure_color: str | None = None
    public_profile_warning_color: str | None = None
    public_profile_banner_overlay_color: str | None = None
    public_profile_panel_opacity: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_panel_opacity"]
    public_profile_block_opacity: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_block_opacity"]
    public_profile_background_dim: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_background_dim"]
    public_profile_background_blur: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_background_blur"]
    public_profile_banner_height: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_height"]
    public_profile_banner_opacity: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_opacity"]
    public_profile_banner_depth: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_depth"]
    public_profile_card_radius: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_card_radius"]
    public_profile_content_width: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_content_width"]
    public_profile_section_gap: int = PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_section_gap"]
    public_profile_avatar_shape: str = PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE
    public_profile_animation_style: str = PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE
    public_profile_section_order: str = PUBLIC_PROFILE_DEFAULT_SECTION_ORDER
    public_profile_section_layout: str = PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT
    public_profile_show_avatar: bool = True
    public_profile_show_banner: bool = True
    public_profile_show_bio: bool = True
    public_profile_show_stats: bool = True
    public_profile_show_score: bool = True
    public_profile_show_outcomes: bool = True
    public_profile_show_totals: bool = True
    public_profile_show_topics: bool = True
    public_profile_show_recent: bool = True
    public_profile_recent_attempts_limit: int = PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT
    public_profile_show_weekly: bool = True
    public_profile_show_email: bool = False
    public_profile_show_role: bool = True
    tests_done: int | None = None
    passed_tests: int | None = None
    failed_tests: int | None = None
    disqualified_tests: int | None = None
    abandoned_tests: int | None = None
    success_rate_percent: float | None = None
    average_score_percent: float | None = None
    best_score_percent: float | None = None
    topic_stats: list[PublicProfileTopicStatOut] = Field(default_factory=list)
    recent_results: list[PublicProfileRecentResultOut] = Field(default_factory=list)
    weekly_activity: list[PublicProfileWeekOut] = Field(default_factory=list)
    awards: list[AwardOut] = Field(default_factory=list)


class AttemptAdminOut(BaseModel):
    id: int
    status: str
    score: int
    total_questions: int
    max_score: int
    success_percent: float
    cheat_violations: int
    passed: bool
    disqualified: bool
    abandoned: bool = False
    started_at: dt.datetime
    ended_at: dt.datetime | None
    topic_name: str
    level_name: str


class UserAdminStatsOut(BaseModel):
    user: UserOut
    tests_done: int
    passed_tests: int
    failed_tests: int
    disqualified_tests: int = 0
    abandoned_tests: int = 0
    success_rate_percent: float
    attempts: list[AttemptAdminOut]


class UserAdminUpdateIn(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=120)
    email: EmailStr | None = None
    role: UserRole | None = None
    credits: int | None = Field(default=None, ge=0)
    is_active: bool | None = None
    show_public_awards: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)


class TestConfigUpdateIn(BaseModel):
    topic_name: str | None = Field(default=None, min_length=1, max_length=120)
    level_name: str | None = Field(default=None, min_length=1, max_length=120)
    duration_seconds: int | None = Field(default=None, ge=30, le=14_400)
    passing_percent: float | None = Field(default=None, ge=1, le=100)
    questions_per_attempt: int | None = Field(default=None, ge=0, le=500)
    shuffle_options: bool | None = None
    max_cheat_violations: int | None = Field(default=None, ge=1, le=20)
    is_active: bool | None = None
    status: TestConfigStatus | None = None
    review_show_section_breakdown: bool | None = None
    review_show_wrong_answers: bool | None = None
    review_show_correct_answers: bool | None = None
    review_show_open_answers: bool | None = None
    review_show_time_spent: bool | None = None
    certificate_enabled: bool | None = None
    badge_enabled: bool | None = None
    badge_threshold_percent: float | None = Field(default=None, ge=1, le=100)
    badge_asset: str | None = None
    assessment_visibility: AssessmentVisibility | None = None


class QuestionUpdateIn(BaseModel):
    section_id: int | None = None
    question_text: str | None = Field(default=None, min_length=5)
    question_type: QuestionType | None = None
    options: list[str] | None = Field(default=None, max_length=10)
    correct_indices: list[int] | None = None
    accepted_answers: list[str] | None = Field(default=None, max_length=10)
    points: int | None = Field(default=None, ge=1, le=100)


class QuestionBatchUpdateIn(BaseModel):
    question_ids: list[int] = Field(min_length=1, max_length=500)
    section_id: int | None = None
    points: int | None = Field(default=None, ge=1, le=100)


class QuestionBatchDeleteIn(BaseModel):
    question_ids: list[int] = Field(min_length=1, max_length=500)


class SocialCommentCreateIn(BaseModel):
    content: str = Field(min_length=1, max_length=1000)


class SocialCommentOut(BaseModel):
    id: int
    test_config_id: int
    user_id: int
    username: str
    role: UserRole
    content: str
    created_at: dt.datetime


class SocialActiveUserOut(BaseModel):
    id: int
    username: str
    role: UserRole
    tests_done: int
    success_rate_percent: float
    follower_count: int


class SocialResultOut(BaseModel):
    attempt_id: int
    user_id: int
    username: str
    role: UserRole
    topic_name: str
    level_name: str
    passing_percent: float
    score: int
    total_questions: int
    max_score: int
    passed: bool
    disqualified: bool
    abandoned: bool = False
    success_percent: float
    ended_at: dt.datetime | None


class TestResultHistoryOut(SocialResultOut):
    test_config_id: int


class SocialDashboardOut(BaseModel):
    tests: list[TestConfigOut]
    courses: list["CourseOut"] = Field(default_factory=list)
    active_users: list[SocialActiveUserOut]
    recent_results: list[SocialResultOut]
    following_user_ids: list[int]
    assignments: list["AssignmentUserOut"] = Field(default_factory=list)
    learning_assignments: list["LearningAssignmentOut"] = Field(default_factory=list)
    leaderboard: list["LearningLeaderboardOut"] = Field(default_factory=list)


class PublishTestOut(BaseModel):
    test_config: TestConfigOut
    version_id: int
    version_number: int


class AttemptReviewAnswerOut(BaseModel):
    question_id: int | None = None
    question_version_id: int | None = None
    display_order: int
    section_title: str
    question_text: str
    question_type: QuestionType
    selected_answer: dict
    correct_answer: dict | None = None
    open_answer_text: str | None = None
    is_correct: bool
    awarded_points: int
    max_points: int
    time_spent_seconds: int | None = None


class AttemptReviewSectionOut(BaseModel):
    title: str
    answered: int
    total: int
    score: int
    max_score: int
    correct: int


class AttemptReviewOut(BaseModel):
    attempt_id: int
    summary_only: bool = False
    passed: bool
    score: int
    max_score: int
    success_percent: float
    started_at: dt.datetime
    ended_at: dt.datetime | None
    sections: list[AttemptReviewSectionOut] = Field(default_factory=list)
    wrong_answers: list[AttemptReviewAnswerOut] = Field(default_factory=list)
    answers: list[AttemptReviewAnswerOut] = Field(default_factory=list)
    visibility: dict[str, bool] = Field(default_factory=dict)


class QuestionAnalyticsOut(BaseModel):
    question_id: int | None = None
    question_version_id: int | None = None
    test_config_id: int | None = None
    test_version_id: int | None = None
    section_title: str
    question_text: str
    question_type: QuestionType
    attempts: int
    correct_percent: float
    average_score: float
    max_score: int
    most_chosen_wrong_answer: str | None = None


class GroupIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = ""
    user_ids: list[int] = Field(default_factory=list, max_length=500)


class GroupOut(BaseModel):
    id: int
    name: str
    description: str
    user_ids: list[int] = Field(default_factory=list)
    member_count: int = 0


class AssignmentCreateIn(BaseModel):
    test_config_id: int
    title: str = Field(min_length=1, max_length=200)
    deadline_at: dt.datetime | None = None
    attempts_allowed: int = Field(default=1, ge=1, le=100)
    required: bool = True
    pass_required: bool = True
    consume_credits: bool = False
    is_active: bool = True
    user_ids: list[int] = Field(default_factory=list, max_length=500)
    group_ids: list[int] = Field(default_factory=list, max_length=200)


class AssignmentOut(BaseModel):
    id: int
    test_config_id: int
    test_version_id: int | None = None
    title: str
    deadline_at: dt.datetime | None = None
    attempts_allowed: int
    required: bool
    pass_required: bool
    consume_credits: bool
    is_active: bool
    user_ids: list[int] = Field(default_factory=list)
    group_ids: list[int] = Field(default_factory=list)


class AssignmentUserOut(BaseModel):
    id: int
    test_config: TestConfigOut
    title: str
    deadline_at: dt.datetime | None = None
    attempts_allowed: int
    attempts_used: int
    passed: bool
    required: bool
    pass_required: bool
    consume_credits: bool
    can_start: bool


class AssetOut(BaseModel):
    id: int
    filename: str
    content_type: str
    size_bytes: int
    url: str | None = None
    storage_backend: str
    created_at: dt.datetime


class AssetUploadUrlOut(BaseModel):
    upload_url: str
    method: str = "POST"
    form_field: str = "file"
    storage_backend: str = "local"
    bucket: str = LEARNING_ASSET_BUCKET
    asset: AssetOut | None = None
    object_key: str | None = None
    headers: dict[str, str] = Field(default_factory=dict)
    expires_in_seconds: int = MINIO_SIGNED_URL_SECONDS


class CourseBlockProgressOut(BaseModel):
    status: LearningProgressStatus = LearningProgressStatus.NOT_STARTED
    progress_percent: float = 0.0
    media_position_seconds: int = 0
    media_duration_seconds: int = 0
    response_text: str = ""
    violations: int = 0
    completed_at: dt.datetime | None = None
    attempt_id: int | None = None


class CourseBlockOut(BaseModel):
    id: int
    section_id: int
    title: str
    description: str = ""
    block_type: CourseBlockType
    position: int
    required: bool
    content: dict = Field(default_factory=dict)
    estimated_minutes: int = 0
    alt_text: str = ""
    transcript: str = ""
    source_label: str = ""
    rubric: dict = Field(default_factory=dict)
    completion_rule: str = "manual"
    asset: AssetOut | None = None
    external_url: str | None = None
    test_config: TestConfigOut | None = None
    gate_type: CourseGateType = CourseGateType.NONE
    completion_threshold_percent: int = 95
    strict_media: bool = False
    max_media_violations: int = 3
    xp_reward: int = 10
    locked: bool = False
    progress: CourseBlockProgressOut | None = None


class CourseSectionOut(BaseModel):
    id: int
    chapter_id: int
    title: str
    description: str = ""
    estimated_minutes: int = 0
    position: int
    blocks: list[CourseBlockOut] = Field(default_factory=list)


class CourseChapterOut(BaseModel):
    id: int
    course_id: int
    title: str
    description: str = ""
    estimated_minutes: int = 0
    learning_objectives: list[str] = Field(default_factory=list)
    position: int
    sections: list[CourseSectionOut] = Field(default_factory=list)


class CourseProgressOut(BaseModel):
    status: LearningProgressStatus = LearningProgressStatus.NOT_STARTED
    percent_complete: float = 0.0
    enrollment_source: str = ""
    assignment_id: int | None = None
    deadline_at: dt.datetime | None = None
    last_activity_at: dt.datetime | None = None
    started_at: dt.datetime | None = None
    completed_at: dt.datetime | None = None


class CourseOut(BaseModel):
    id: int
    title: str
    slug: str
    subtitle: str = ""
    summary: str = ""
    level: str = ""
    language: str = "English"
    instructor_name: str = ""
    estimated_minutes: int = 0
    skills: list[str] = Field(default_factory=list)
    learning_objectives: list[str] = Field(default_factory=list)
    status: CourseStatus
    visibility: CourseVisibility
    cover_url: str | None = None
    xp_reward: int = 100
    completion_badge_enabled: bool = True
    certificate_enabled: bool = False
    badge_enabled: bool = True
    strict_media: bool = False
    max_media_violations: int = 3
    chapter_count: int = 0
    section_count: int = 0
    block_count: int = 0
    required_block_count: int = 0
    created_by_id: int | None = None
    created_by_username: str | None = None
    content_origin: ContentOrigin = ContentOrigin.OFFICIAL
    approval_status: ContentApprovalStatus = ContentApprovalStatus.DRAFT
    official: bool = False
    official_verified_by_id: int | None = None
    official_verified_at: dt.datetime | None = None
    approved_revision_id: int | None = None
    progress: CourseProgressOut | None = None
    chapters: list[CourseChapterOut] = Field(default_factory=list)


class CourseCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=220)
    subtitle: str = Field(default="", max_length=260)
    summary: str = Field(default="", max_length=4000)
    level: str = Field(default="", max_length=80)
    language: str = Field(default="English", max_length=80)
    instructor_name: str = Field(default="", max_length=160)
    estimated_minutes: int = Field(default=0, ge=0, le=100000)
    skills: list[str] = Field(default_factory=list, max_length=40)
    learning_objectives: list[str] = Field(default_factory=list, max_length=40)
    visibility: CourseVisibility = CourseVisibility.PRIVATE
    cover_url: str | None = Field(default=None, max_length=800)
    xp_reward: int = Field(default=100, ge=0, le=10000)
    completion_badge_enabled: bool = True
    certificate_enabled: bool = False
    badge_enabled: bool = True
    strict_media: bool = False
    max_media_violations: int = Field(default=3, ge=0, le=20)


class CourseUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=220)
    subtitle: str | None = Field(default=None, max_length=260)
    summary: str | None = Field(default=None, max_length=4000)
    level: str | None = Field(default=None, max_length=80)
    language: str | None = Field(default=None, max_length=80)
    instructor_name: str | None = Field(default=None, max_length=160)
    estimated_minutes: int | None = Field(default=None, ge=0, le=100000)
    skills: list[str] | None = Field(default=None, max_length=40)
    learning_objectives: list[str] | None = Field(default=None, max_length=40)
    visibility: CourseVisibility | None = None
    status: CourseStatus | None = None
    cover_url: str | None = Field(default=None, max_length=800)
    xp_reward: int | None = Field(default=None, ge=0, le=10000)
    completion_badge_enabled: bool | None = None
    certificate_enabled: bool | None = None
    badge_enabled: bool | None = None
    strict_media: bool | None = None
    max_media_violations: int | None = Field(default=None, ge=0, le=20)


class CourseChapterIn(BaseModel):
    title: str = Field(min_length=1, max_length=220)
    description: str = Field(default="", max_length=4000)
    estimated_minutes: int = Field(default=0, ge=0, le=100000)
    learning_objectives: list[str] = Field(default_factory=list, max_length=40)
    position: int | None = Field(default=None, ge=1, le=1000)


class CourseSectionIn(BaseModel):
    chapter_id: int | None = Field(default=None, ge=1)
    title: str = Field(min_length=1, max_length=220)
    description: str = Field(default="", max_length=4000)
    estimated_minutes: int = Field(default=0, ge=0, le=100000)
    position: int | None = Field(default=None, ge=1, le=1000)


class CourseBlockIn(BaseModel):
    section_id: int | None = None
    title: str = Field(min_length=1, max_length=220)
    description: str = Field(default="", max_length=4000)
    block_type: CourseBlockType = CourseBlockType.RICH_TEXT
    position: int | None = Field(default=None, ge=1, le=2000)
    required: bool = True
    content: dict = Field(default_factory=dict)
    estimated_minutes: int = Field(default=0, ge=0, le=100000)
    alt_text: str = Field(default="", max_length=1000)
    transcript: str = Field(default="", max_length=20000)
    source_label: str = Field(default="", max_length=220)
    rubric: dict = Field(default_factory=dict)
    completion_rule: str = Field(default="manual", max_length=40)
    asset_id: int | None = None
    external_url: str | None = Field(default=None, max_length=1000)
    test_config_id: int | None = None
    gate_type: CourseGateType = CourseGateType.NONE
    completion_threshold_percent: int = Field(default=95, ge=1, le=100)
    strict_media: bool = False
    max_media_violations: int = Field(default=3, ge=0, le=20)
    xp_reward: int = Field(default=10, ge=0, le=5000)


class CourseBlockProgressIn(BaseModel):
    progress_percent: float = Field(default=0.0, ge=0, le=100)
    media_position_seconds: int = Field(default=0, ge=0)
    media_duration_seconds: int = Field(default=0, ge=0)
    response_text: str | None = Field(default=None, max_length=20000)
    completed: bool = False
    violation_reason: str | None = Field(default=None, max_length=120)


class LearningAssignmentCreateIn(BaseModel):
    target_type: LearningAssignmentTargetType
    course_id: int | None = None
    test_config_id: int | None = None
    title: str = Field(min_length=1, max_length=220)
    deadline_at: dt.datetime | None = None
    required: bool = True
    pass_required: bool = True
    consume_credits: bool = False
    is_active: bool = True
    user_ids: list[int] = Field(default_factory=list, max_length=500)
    group_ids: list[int] = Field(default_factory=list, max_length=200)


class LearningAssignmentOut(BaseModel):
    id: int
    target_type: LearningAssignmentTargetType
    course: CourseOut | None = None
    test_config: TestConfigOut | None = None
    title: str
    deadline_at: dt.datetime | None = None
    required: bool
    pass_required: bool
    consume_credits: bool
    is_active: bool
    user_ids: list[int] = Field(default_factory=list)
    group_ids: list[int] = Field(default_factory=list)
    can_start: bool = True


class LearningLeaderboardOut(BaseModel):
    user_id: int
    username: str
    xp: int
    completed_courses: int
    completed_blocks: int
    passed_assessments: int


class CourseLaunchIn(BaseModel):
    access_mode: CourseVisibility = CourseVisibility.PRIVATE
    title: str | None = Field(default=None, max_length=220)
    deadline_at: dt.datetime | None = None
    user_ids: list[int] = Field(default_factory=list, max_length=500)
    group_ids: list[int] = Field(default_factory=list, max_length=200)


class CourseReadinessItemOut(BaseModel):
    key: str
    label: str
    ok: bool
    detail: str = ""


class CourseReadinessOut(BaseModel):
    course_id: int
    ready: bool
    items: list[CourseReadinessItemOut]


class CourseLearnerOut(BaseModel):
    user_id: int
    username: str
    email: str
    status: LearningProgressStatus
    percent_complete: float
    enrollment_source: str = ""
    deadline_at: dt.datetime | None = None
    started_at: dt.datetime | None = None
    completed_at: dt.datetime | None = None
    last_activity_at: dt.datetime | None = None
    overdue: bool = False


class CourseAnalyticsOut(BaseModel):
    course_id: int
    enrolled: int
    not_started: int
    in_progress: int
    completed: int
    average_progress: float
    overdue: int
    assessment_pass_rate: float
    stuck_blocks: list[dict] = Field(default_factory=list)
    item_engagement: list[dict] = Field(default_factory=list)


class CourseActivityOut(BaseModel):
    id: int
    user_id: int
    username: str
    event_type: str
    xp: int
    block_id: int | None = None
    test_config_id: int | None = None
    attempt_id: int | None = None
    metadata: dict = Field(default_factory=dict)
    created_at: dt.datetime


class CourseAuthoringSuggestionIn(BaseModel):
    title: str = Field(default="", max_length=220)
    audience: str = Field(default="", max_length=500)
    goal: str = Field(default="", max_length=1000)
    level: str = Field(default="", max_length=80)
    duration_minutes: int = Field(default=120, ge=15, le=100000)
    skills: list[str] = Field(default_factory=list, max_length=20)


class CourseAuthoringSuggestionOut(BaseModel):
    provider: str = "manual_template"
    course: dict = Field(default_factory=dict)
    modules: list[dict] = Field(default_factory=list)
    assessments: list[dict] = Field(default_factory=list)


SITE_SCOPE_ID: int | None = None
ALL_PERMISSIONS = {
    "access.manage",
    "access.request.review",
    "content.mark_official",
    "course.create",
    "course.view_admin",
    "course.edit",
    "course.submit_for_approval",
    "course.approve_publish",
    "course.publish",
    "course.view_results",
    "course.delete",
    "assessment.create",
    "assessment.view_admin",
    "assessment.edit",
    "assessment.submit_for_approval",
    "assessment.approve_publish",
    "assessment.publish",
    "assessment.review_attempts",
    "assessment.grade",
    "assessment.view_results",
    "assessment.delete",
    "user.view",
    "user.create",
    "user.update_basic",
    "report.view",
    "asset.upload",
    "audit.view",
}
ADMIN_OPERATIONAL_PERMISSIONS = {
    "access.request.review",
    "content.mark_official",
    "course.create",
    "course.view_admin",
    "course.approve_publish",
    "course.publish",
    "course.view_results",
    "assessment.create",
    "assessment.view_admin",
    "assessment.approve_publish",
    "assessment.publish",
    "assessment.review_attempts",
    "assessment.grade",
    "assessment.view_results",
    "user.view",
    "user.create",
    "user.update_basic",
    "report.view",
    "asset.upload",
    "audit.view",
}
COURSE_CREATOR_PERMISSIONS = {
    "access.manage",
    "asset.upload",
    "course.view_admin",
    "course.edit",
    "course.submit_for_approval",
    "course.view_results",
    "course.delete",
}
ASSESSMENT_CREATOR_PERMISSIONS = {
    "access.manage",
    "asset.upload",
    "assessment.view_admin",
    "assessment.edit",
    "assessment.submit_for_approval",
    "assessment.review_attempts",
    "assessment.grade",
    "assessment.view_results",
    "assessment.delete",
}
STUDIO_PERMISSIONS = {
    "course.view_admin",
    "course.edit",
    "course.submit_for_approval",
    "course.approve_publish",
    "course.publish",
    "assessment.view_admin",
    "assessment.edit",
    "assessment.submit_for_approval",
    "assessment.approve_publish",
    "assessment.publish",
    "assessment.review_attempts",
    "assessment.grade",
    "access.manage",
    "access.request.review",
}


def clean_permission(value: str) -> str:
    permission = str(value or "").strip()
    if permission not in ALL_PERMISSIONS:
        raise HTTPException(status_code=400, detail=f"Unknown permission: {permission}")
    return permission


def normalize_access_scope(scope_type: AccessScopeType | str, scope_id: int | None = None) -> tuple[str, int | None]:
    scope_value = scope_type.value if isinstance(scope_type, AccessScopeType) else str(scope_type or "")
    if scope_value not in {item.value for item in AccessScopeType}:
        raise HTTPException(status_code=400, detail="Invalid access scope.")
    if scope_value == AccessScopeType.SITE.value:
        return scope_value, None
    if scope_id is None or int(scope_id) <= 0:
        raise HTTPException(status_code=400, detail=f"{scope_value} access requires a scope id.")
    return scope_value, int(scope_id)


def serialize_access_grant(grant: AccessGrant) -> AccessGrantOut:
    return AccessGrantOut(
        id=grant.id,
        user_id=grant.user_id,
        username=grant.user.username if grant.user else None,
        permission=grant.permission,
        scope_type=AccessScopeType(grant.scope_type),
        scope_id=grant.scope_id,
        granted_by_id=grant.granted_by_id,
        expires_at=grant.expires_at,
        created_at=grant.created_at,
    )


def serialize_access_request(request: AccessRequest) -> AccessRequestOut:
    return AccessRequestOut(
        id=request.id,
        requester_id=request.requester_id,
        requester_username=request.requester.username if request.requester else None,
        target_user_id=request.target_user_id,
        target_username=request.target_user.username if request.target_user else None,
        permissions=[str(item) for item in parse_json_list(request.permissions_json) if str(item).strip()],
        scope_type=AccessScopeType(request.scope_type),
        scope_id=request.scope_id,
        reason=request.reason or "",
        status=AccessRequestStatus(request.status),
        reviewed_by_id=request.reviewed_by_id,
        decision_note=request.decision_note or "",
        created_at=request.created_at,
        reviewed_at=request.reviewed_at,
    )


def access_grant_is_active(grant: AccessGrant, now: dt.datetime | None = None) -> bool:
    if grant.expires_at is None:
        return True
    return grant.expires_at > (now or dt.datetime.utcnow())


def user_access_grants(db: Session, user: User) -> list[AccessGrant]:
    now = dt.datetime.utcnow()
    grants = db.scalars(
        select(AccessGrant)
        .where(
            AccessGrant.user_id == user.id,
            or_(AccessGrant.expires_at.is_(None), AccessGrant.expires_at > now),
        )
        .order_by(AccessGrant.scope_type.asc(), AccessGrant.scope_id.asc().nulls_first(), AccessGrant.permission.asc())
    ).all()
    return list(grants)


def has_access(
    db: Session,
    user: User,
    permission: str,
    scope_type: AccessScopeType | str = AccessScopeType.SITE,
    scope_id: int | None = None,
) -> bool:
    permission = clean_permission(permission)
    if not user.is_active:
        return False
    if user.role == UserRole.SUPER_ADMIN.value:
        return True
    if permission in {"course.create", "assessment.create"}:
        return True
    scope_value, clean_scope_id = normalize_access_scope(scope_type, scope_id)
    now = dt.datetime.utcnow()
    exact_filters = [
        AccessGrant.user_id == user.id,
        AccessGrant.permission == permission,
        or_(AccessGrant.expires_at.is_(None), AccessGrant.expires_at > now),
        or_(
            AccessGrant.scope_type == AccessScopeType.SITE.value,
            (AccessGrant.scope_type == scope_value) & (AccessGrant.scope_id == clean_scope_id),
        ),
    ]
    return db.scalar(select(func.count(AccessGrant.id)).where(*exact_filters)) > 0


def require_access(
    db: Session,
    user: User,
    permission: str,
    scope_type: AccessScopeType | str = AccessScopeType.SITE,
    scope_id: int | None = None,
) -> None:
    if not has_access(db, user, permission, scope_type, scope_id):
        raise HTTPException(status_code=403, detail="You do not have permission for this action.")


def grant_access(
    db: Session,
    target_user: User,
    permission: str,
    scope_type: AccessScopeType | str,
    scope_id: int | None,
    *,
    granted_by_id: int | None,
    expires_at: dt.datetime | None = None,
) -> AccessGrant:
    permission = clean_permission(permission)
    scope_value, clean_scope_id = normalize_access_scope(scope_type, scope_id)
    existing = db.scalar(
        select(AccessGrant).where(
            AccessGrant.user_id == target_user.id,
            AccessGrant.permission == permission,
            AccessGrant.scope_type == scope_value,
            AccessGrant.scope_id.is_(None) if clean_scope_id is None else AccessGrant.scope_id == clean_scope_id,
        )
    )
    if existing:
        existing.expires_at = expires_at
        existing.granted_by_id = granted_by_id
        return existing
    grant = AccessGrant(
        user_id=target_user.id,
        permission=permission,
        scope_type=scope_value,
        scope_id=clean_scope_id,
        granted_by_id=granted_by_id,
        expires_at=expires_at,
    )
    db.add(grant)
    return grant


def grant_many_permissions(
    db: Session,
    target_user: User,
    permissions: set[str],
    scope_type: AccessScopeType | str,
    scope_id: int | None,
    *,
    granted_by_id: int | None,
) -> None:
    for permission in sorted(permissions):
        grant_access(db, target_user, permission, scope_type, scope_id, granted_by_id=granted_by_id)


def seed_system_access_grants() -> None:
    with SessionLocal() as db:
        changed = False
        for user in db.scalars(select(User).order_by(User.id.asc())).all():
            if user.role == UserRole.SUPER_ADMIN.value:
                before = len(user_access_grants(db, user))
                grant_many_permissions(db, user, ALL_PERMISSIONS, AccessScopeType.SITE, None, granted_by_id=None)
                changed = changed or len(user_access_grants(db, user)) != before
            elif user.role == UserRole.ADMIN.value:
                before = len(user_access_grants(db, user))
                stale_seeded_grants = db.scalars(
                    select(AccessGrant).where(
                        AccessGrant.user_id == user.id,
                        AccessGrant.scope_type == AccessScopeType.SITE.value,
                        AccessGrant.granted_by_id.is_(None),
                        ~AccessGrant.permission.in_(ADMIN_OPERATIONAL_PERMISSIONS),
                    )
                ).all()
                for grant in stale_seeded_grants:
                    db.delete(grant)
                changed = changed or bool(stale_seeded_grants)
                grant_many_permissions(db, user, ADMIN_OPERATIONAL_PERMISSIONS, AccessScopeType.SITE, None, granted_by_id=None)
                changed = changed or len(user_access_grants(db, user)) != before
        if changed:
            db.commit()


def user_can_use_studio(db: Session, user: User) -> bool:
    if user.role == UserRole.SUPER_ADMIN.value:
        return True
    if has_access(db, user, "course.create") or has_access(db, user, "assessment.create"):
        return True
    return any(grant.permission in STUDIO_PERMISSIONS for grant in user_access_grants(db, user))


def serialize_user_with_access(db: Session, user: User) -> UserOut:
    output = serialize_user(user)
    grants = [serialize_access_grant(grant) for grant in user_access_grants(db, user)]
    site_permissions = sorted({grant.permission for grant in grants if grant.scope_type == AccessScopeType.SITE})
    return output.model_copy(
        update={
            "access_grants": grants,
            "site_permissions": site_permissions,
            "can_create_courses": has_access(db, user, "course.create"),
            "can_create_assessments": has_access(db, user, "assessment.create"),
            "can_use_studio": user_can_use_studio(db, user),
        }
    )


def serialize_user(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        role=UserRole(user.role),
        credits=user.credits,
        is_active=user.is_active,
        profile_public=bool(getattr(user, "profile_public", False)),
        profile_picture_url=servable_profile_image_url(getattr(user, "profile_picture_url", None)),
        show_public_awards=bool(user.show_public_awards),
        public_profile_headline=getattr(user, "public_profile_headline", None),
        public_profile_bio=getattr(user, "public_profile_bio", None),
        public_profile_background_url=servable_profile_image_url(getattr(user, "public_profile_background_url", None)),
        public_profile_page_background_url=servable_profile_image_url(getattr(user, "public_profile_page_background_url", None)),
        public_profile_accent_color=getattr(user, "public_profile_accent_color", None),
        public_profile_page_background_color=getattr(user, "public_profile_page_background_color", None),
        public_profile_panel_color=getattr(user, "public_profile_panel_color", None),
        public_profile_text_color=getattr(user, "public_profile_text_color", None),
        public_profile_muted_color=getattr(user, "public_profile_muted_color", None),
        public_profile_border_color=getattr(user, "public_profile_border_color", None),
        public_profile_success_color=getattr(user, "public_profile_success_color", None),
        public_profile_failure_color=getattr(user, "public_profile_failure_color", None),
        public_profile_warning_color=getattr(user, "public_profile_warning_color", None),
        public_profile_banner_overlay_color=getattr(user, "public_profile_banner_overlay_color", None),
        public_profile_panel_opacity=int(getattr(user, "public_profile_panel_opacity", PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_panel_opacity"]) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_panel_opacity"]),
        public_profile_block_opacity=int(getattr(user, "public_profile_block_opacity", PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_block_opacity"]) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_block_opacity"]),
        public_profile_background_dim=int(getattr(user, "public_profile_background_dim", PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_background_dim"]) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_background_dim"]),
        public_profile_background_blur=int(getattr(user, "public_profile_background_blur", PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_background_blur"]) or 0),
        public_profile_banner_height=int(getattr(user, "public_profile_banner_height", PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_height"]) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_height"]),
        public_profile_banner_opacity=int(getattr(user, "public_profile_banner_opacity", PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_opacity"]) or 0),
        public_profile_banner_depth=int(getattr(user, "public_profile_banner_depth", PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_depth"]) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_depth"]),
        public_profile_card_radius=int(getattr(user, "public_profile_card_radius", PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_card_radius"]) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_card_radius"]),
        public_profile_content_width=int(getattr(user, "public_profile_content_width", PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_content_width"]) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_content_width"]),
        public_profile_section_gap=int(getattr(user, "public_profile_section_gap", PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_section_gap"]) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_section_gap"]),
        public_profile_avatar_shape=getattr(user, "public_profile_avatar_shape", PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE) or PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE,
        public_profile_animation_style=getattr(user, "public_profile_animation_style", PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE) or PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE,
        public_profile_section_order=sanitize_public_section_order(getattr(user, "public_profile_section_order", PUBLIC_PROFILE_DEFAULT_SECTION_ORDER)),
        public_profile_section_layout=sanitize_public_section_layout(getattr(user, "public_profile_section_layout", PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT)),
        public_profile_show_avatar=bool(getattr(user, "public_profile_show_avatar", True)),
        public_profile_show_banner=bool(getattr(user, "public_profile_show_banner", True)),
        public_profile_show_bio=bool(getattr(user, "public_profile_show_bio", True)),
        public_profile_show_stats=bool(getattr(user, "public_profile_show_stats", True)),
        public_profile_show_score=public_profile_score_flag(user, "public_profile_show_score"),
        public_profile_show_outcomes=public_profile_score_flag(user, "public_profile_show_outcomes"),
        public_profile_show_totals=public_profile_score_flag(user, "public_profile_show_totals"),
        public_profile_show_topics=bool(getattr(user, "public_profile_show_topics", True)),
        public_profile_show_recent=bool(getattr(user, "public_profile_show_recent", True)),
        public_profile_recent_attempts_limit=public_profile_recent_limit(user),
        public_profile_show_weekly=bool(getattr(user, "public_profile_show_weekly", True)),
        public_profile_show_email=bool(getattr(user, "public_profile_show_email", False)),
        public_profile_show_role=bool(getattr(user, "public_profile_show_role", True)),
    )


def public_profile_number(user: User, field: str) -> int:
    default = PUBLIC_PROFILE_NUMERIC_DEFAULTS[field]
    value = getattr(user, field, default)
    return int(default if value is None else value)


def public_profile_score_flag(user: User, field: str) -> bool:
    legacy_visible = bool(getattr(user, "public_profile_show_stats", True))
    return bool(getattr(user, field, legacy_visible))


def public_profile_recent_limit(user: User) -> int:
    value = getattr(user, "public_profile_recent_attempts_limit", PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT)
    try:
        clean = int(value)
    except (TypeError, ValueError):
        clean = PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT
    return max(1, min(PUBLIC_PROFILE_RECENT_ATTEMPTS_MAX, clean))


def serialize_account_settings(user: User) -> AccountSettingsOut:
    return AccountSettingsOut(
        profile_public=bool(user.profile_public),
        profile_picture_url=servable_profile_image_url(user.profile_picture_url),
        show_public_awards=bool(user.show_public_awards),
        public_profile_headline=user.public_profile_headline,
        public_profile_bio=user.public_profile_bio,
        public_profile_background_url=servable_profile_image_url(user.public_profile_background_url),
        public_profile_page_background_url=servable_profile_image_url(user.public_profile_page_background_url),
        public_profile_accent_color=user.public_profile_accent_color,
        public_profile_page_background_color=user.public_profile_page_background_color,
        public_profile_panel_color=user.public_profile_panel_color,
        public_profile_text_color=user.public_profile_text_color,
        public_profile_muted_color=getattr(user, "public_profile_muted_color", None),
        public_profile_border_color=getattr(user, "public_profile_border_color", None),
        public_profile_success_color=getattr(user, "public_profile_success_color", None),
        public_profile_failure_color=getattr(user, "public_profile_failure_color", None),
        public_profile_warning_color=getattr(user, "public_profile_warning_color", None),
        public_profile_banner_overlay_color=getattr(user, "public_profile_banner_overlay_color", None),
        public_profile_panel_opacity=public_profile_number(user, "public_profile_panel_opacity"),
        public_profile_block_opacity=public_profile_number(user, "public_profile_block_opacity"),
        public_profile_background_dim=public_profile_number(user, "public_profile_background_dim"),
        public_profile_background_blur=public_profile_number(user, "public_profile_background_blur"),
        public_profile_banner_height=public_profile_number(user, "public_profile_banner_height"),
        public_profile_banner_opacity=public_profile_number(user, "public_profile_banner_opacity"),
        public_profile_banner_depth=public_profile_number(user, "public_profile_banner_depth"),
        public_profile_card_radius=public_profile_number(user, "public_profile_card_radius"),
        public_profile_content_width=public_profile_number(user, "public_profile_content_width"),
        public_profile_section_gap=public_profile_number(user, "public_profile_section_gap"),
        public_profile_avatar_shape=getattr(user, "public_profile_avatar_shape", PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE) or PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE,
        public_profile_animation_style=getattr(user, "public_profile_animation_style", PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE) or PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE,
        public_profile_section_order=sanitize_public_section_order(getattr(user, "public_profile_section_order", PUBLIC_PROFILE_DEFAULT_SECTION_ORDER)),
        public_profile_section_layout=sanitize_public_section_layout(getattr(user, "public_profile_section_layout", PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT)),
        public_profile_show_avatar=bool(getattr(user, "public_profile_show_avatar", True)),
        public_profile_show_banner=bool(getattr(user, "public_profile_show_banner", True)),
        public_profile_show_bio=bool(getattr(user, "public_profile_show_bio", True)),
        public_profile_show_stats=bool(user.public_profile_show_stats),
        public_profile_show_score=public_profile_score_flag(user, "public_profile_show_score"),
        public_profile_show_outcomes=public_profile_score_flag(user, "public_profile_show_outcomes"),
        public_profile_show_totals=public_profile_score_flag(user, "public_profile_show_totals"),
        public_profile_show_topics=bool(user.public_profile_show_topics),
        public_profile_show_recent=bool(user.public_profile_show_recent),
        public_profile_recent_attempts_limit=public_profile_recent_limit(user),
        public_profile_show_weekly=bool(user.public_profile_show_weekly),
        public_profile_show_email=bool(user.public_profile_show_email),
        public_profile_show_role=bool(user.public_profile_show_role),
    )


def attempt_is_abandoned(attempt: Attempt) -> bool:
    return attempt.status == AttemptStatus.ABANDONED.value


def profile_attempt_totals(db: Session, user: User) -> tuple[int, int, int, int, int, float]:
    attempts = db.scalars(select(Attempt).where(Attempt.user_id == user.id)).all()
    finalized_attempts = [item for item in attempts if item.status != AttemptStatus.IN_PROGRESS.value]
    tests_done = len(finalized_attempts)
    passed_tests = len([item for item in finalized_attempts if item.passed and not item.disqualified and not attempt_is_abandoned(item)])
    disqualified_tests = len([item for item in finalized_attempts if item.disqualified])
    abandoned_tests = len([item for item in finalized_attempts if attempt_is_abandoned(item)])
    failed_tests = len([
        item
        for item in finalized_attempts
        if not item.passed and not item.disqualified and not attempt_is_abandoned(item)
    ])
    success_rate = (passed_tests / tests_done * 100) if tests_done else 0.0
    return tests_done, passed_tests, failed_tests, disqualified_tests, abandoned_tests, round(success_rate, 2)


def public_profile_metrics(db: Session, user: User) -> dict:
    attempts = db.scalars(
        select(Attempt)
        .where(Attempt.user_id == user.id, Attempt.status != AttemptStatus.IN_PROGRESS.value)
        .order_by(Attempt.ended_at.asc(), Attempt.id.asc())
    ).all()
    topic_map: dict[str, dict] = {}
    scored_attempts = []
    for attempt in attempts:
        config = attempt.test_config
        ended_at = attempt.ended_at or attempt.started_at
        score_percent = 0.0 if attempt.disqualified or attempt_is_abandoned(attempt) else round((int(attempt.score or 0) / question_max_score(attempt)) * 100, 2)
        topic_name = (config.topic_name if config else None) or "General"
        level_name = (config.level_name if config else None) or "Assessment"
        scored_attempts.append({
            "attempt": attempt,
            "topic_name": topic_name,
            "level_name": level_name,
            "score_percent": score_percent,
            "ended_at": ended_at,
        })
        if topic_name not in topic_map:
            topic_map[topic_name] = {
                "topic_name": topic_name,
                "attempts": 0,
                "passed": 0,
                "failed": 0,
                "disqualified": 0,
                "abandoned": 0,
                "score_total": 0.0,
                "best_score_percent": 0.0,
                "latest_score_percent": 0.0,
                "last_attempt_at": None,
            }
        item = topic_map[topic_name]
        item["attempts"] += 1
        item["score_total"] += score_percent
        item["best_score_percent"] = max(float(item["best_score_percent"]), score_percent)
        if attempt_is_abandoned(attempt):
            item["abandoned"] += 1
        elif attempt.disqualified:
            item["disqualified"] += 1
        elif attempt.passed:
            item["passed"] += 1
        else:
            item["failed"] += 1
        if ended_at and (item["last_attempt_at"] is None or ended_at > item["last_attempt_at"]):
            item["last_attempt_at"] = ended_at
            item["latest_score_percent"] = score_percent

    topic_stats = []
    for item in topic_map.values():
        attempts_count = max(int(item["attempts"]), 1)
        topic_stats.append(PublicProfileTopicStatOut(
            topic_name=item["topic_name"],
            attempts=item["attempts"],
            passed=item["passed"],
            failed=item["failed"],
            disqualified=item["disqualified"],
            abandoned=item["abandoned"],
            avg_score_percent=round(float(item["score_total"]) / attempts_count, 2),
            best_score_percent=round(float(item["best_score_percent"]), 2),
            latest_score_percent=round(float(item["latest_score_percent"]), 2),
            last_attempt_at=item["last_attempt_at"],
        ))
    topic_stats.sort(key=lambda item: (-item.attempts, -item.avg_score_percent, item.topic_name.lower()))

    recent_results = [
        PublicProfileRecentResultOut(
            topic_name=item["topic_name"],
            level_name=item["level_name"],
            success_percent=item["score_percent"],
            passed=bool(item["attempt"].passed and not item["attempt"].disqualified and not attempt_is_abandoned(item["attempt"])),
            disqualified=bool(item["attempt"].disqualified),
            abandoned=attempt_is_abandoned(item["attempt"]),
            ended_at=item["ended_at"],
        )
        for item in sorted(scored_attempts, key=lambda entry: (entry["ended_at"] or dt.datetime.min, entry["attempt"].id), reverse=True)[:PUBLIC_PROFILE_RECENT_ATTEMPTS_MAX]
    ]

    today = dt.datetime.utcnow().date()
    week_start = today - dt.timedelta(days=6)
    weekly_buckets = {}
    for offset in range(7):
        date_value = week_start + dt.timedelta(days=offset)
        weekly_buckets[date_value.isoformat()] = {
            "date": date_value.isoformat(),
            "attempts": 0,
            "passed": 0,
            "failed": 0,
            "disqualified": 0,
            "abandoned": 0,
            "score_total": 0.0,
        }
    for item in scored_attempts:
        ended_at = item["ended_at"]
        if not ended_at:
            continue
        bucket = weekly_buckets.get(ended_at.date().isoformat())
        if not bucket:
            continue
        attempt = item["attempt"]
        bucket["attempts"] += 1
        bucket["score_total"] += float(item["score_percent"])
        if attempt_is_abandoned(attempt):
            bucket["abandoned"] += 1
        elif attempt.disqualified:
            bucket["disqualified"] += 1
        elif attempt.passed:
            bucket["passed"] += 1
        else:
            bucket["failed"] += 1
    weekly_activity = [
        PublicProfileWeekOut(
            date=bucket["date"],
            attempts=bucket["attempts"],
            passed=bucket["passed"],
            failed=bucket["failed"],
            disqualified=bucket["disqualified"],
            abandoned=bucket["abandoned"],
            avg_score_percent=round(bucket["score_total"] / bucket["attempts"], 2) if bucket["attempts"] else 0.0,
        )
        for bucket in weekly_buckets.values()
    ]

    scores = [float(item["score_percent"]) for item in scored_attempts]
    return {
        "disqualified_tests": len([item for item in attempts if item.disqualified]),
        "abandoned_tests": len([item for item in attempts if attempt_is_abandoned(item)]),
        "average_score_percent": round(sum(scores) / len(scores), 2) if scores else 0.0,
        "best_score_percent": round(max(scores), 2) if scores else 0.0,
        "topic_stats": topic_stats,
        "recent_results": recent_results,
        "weekly_activity": weekly_activity,
    }


def apply_public_award_visibility(db: Session, user: User, visible: bool) -> None:
    user.show_public_awards = visible
    awards = db.scalars(select(Award).where(Award.user_id == user.id)).all()
    for award in awards:
        award.public_visible = visible


def serialize_test_config(config: TestConfig) -> TestConfigOut:
    version = active_test_version(config)
    source = version or config
    status_value = config.status or (TestConfigStatus.ACTIVE.value if config.is_active else TestConfigStatus.INACTIVE.value)
    origin = getattr(config, "content_origin", ContentOrigin.OFFICIAL.value) or ContentOrigin.OFFICIAL.value
    approval = getattr(config, "approval_status", ContentApprovalStatus.DRAFT.value) or ContentApprovalStatus.DRAFT.value
    return TestConfigOut(
        id=config.id,
        topic_name=source.topic_name,
        level_name=source.level_name,
        duration_seconds=source.duration_seconds,
        passing_percent=source.passing_percent,
        questions_per_attempt=int(source.questions_per_attempt or 0),
        shuffle_options=bool(source.shuffle_options),
        max_cheat_violations=max(int(source.max_cheat_violations or MAX_CHEAT_VIOLATIONS), 1),
        is_active=config.is_active and status_value == TestConfigStatus.ACTIVE.value,
        status=TestConfigStatus(status_value),
        published_version_id=config.published_version_id,
        published_version_number=int(version.version_number) if version else None,
        question_count=len(config.questions),
        section_count=len(config.sections),
        review_show_section_breakdown=bool(getattr(source, "review_show_section_breakdown", True)),
        review_show_wrong_answers=bool(getattr(source, "review_show_wrong_answers", True)),
        review_show_correct_answers=bool(getattr(source, "review_show_correct_answers", True)),
        review_show_open_answers=bool(getattr(source, "review_show_open_answers", True)),
        review_show_time_spent=bool(getattr(source, "review_show_time_spent", True)),
        certificate_enabled=bool(getattr(source, "certificate_enabled", False)),
        badge_enabled=bool(getattr(source, "badge_enabled", False)),
        badge_threshold_percent=float(getattr(source, "badge_threshold_percent", 90.0) or 90.0),
        badge_asset=getattr(source, "badge_asset", None),
        assessment_visibility=AssessmentVisibility(getattr(source, "assessment_visibility", AssessmentVisibility.PUBLIC.value) or AssessmentVisibility.PUBLIC.value),
        created_by_id=getattr(config, "created_by_id", None),
        created_by_username=config.created_by.username if getattr(config, "created_by", None) else None,
        content_origin=ContentOrigin(origin),
        approval_status=ContentApprovalStatus(approval),
        official=origin == ContentOrigin.OFFICIAL.value,
        official_verified_by_id=getattr(config, "official_verified_by_id", None),
        official_verified_at=getattr(config, "official_verified_at", None),
    )


def serialize_test_section(section: TestSection) -> TestSectionOut:
    return TestSectionOut(
        id=section.id,
        test_config_id=section.test_config_id,
        title=section.title,
        position=max(int(section.position or 1), 1),
        questions_per_attempt=max(int(section.questions_per_attempt or 0), 0),
        shuffle_questions=bool(section.shuffle_questions),
        question_count=len(section.questions),
    )


def serialize_question_admin(question: Question) -> QuestionAdminOut:
    options, correct_indices, accepted_answers = parse_question_details(question.options_json, question.correct_index)
    question_type = parse_question_type(question.question_type)
    return QuestionAdminOut(
        id=question.id,
        section_id=question.section_id,
        section_title=question.section.title if question.section else None,
        test_config_id=question.test_config_id,
        question_text=question.question_text,
        question_type=question_type,
        points=max(int(question.points or 1), 1),
        options=options,
        correct_index=question.correct_index,
        correct_indices=correct_indices,
        accepted_answers=accepted_answers,
    )


def serialize_asset(asset: Asset | None) -> AssetOut | None:
    if asset is None:
        return None
    return AssetOut(
        id=asset.id,
        filename=asset.filename,
        content_type=asset.content_type,
        size_bytes=int(asset.size_bytes or 0),
        url=asset_url(asset),
        storage_backend=asset.storage_backend,
        created_at=asset.created_at,
    )


def course_ordered_blocks(course: Course) -> list[CourseBlock]:
    blocks: list[CourseBlock] = []
    chapters = sorted(course.chapters, key=lambda item: (int(item.position or 0), int(item.id or 0)))
    for chapter in chapters:
        sections = sorted(chapter.sections, key=lambda item: (int(item.position or 0), int(item.id or 0)))
        for section in sections:
            section_blocks = sorted(section.blocks, key=lambda item: (int(item.position or 0), int(item.id or 0)))
            blocks.extend(section_blocks)
    return blocks


def required_course_blocks(course: Course) -> list[CourseBlock]:
    return [block for block in course_ordered_blocks(course) if block.required]


def user_ids_for_learning_assignment(db: Session, assignment: LearningAssignment) -> set[int]:
    user_ids = {
        recipient.recipient_id
        for recipient in assignment.recipients
        if recipient.recipient_type == AssignmentRecipientType.USER.value
    }
    group_ids = [
        recipient.recipient_id
        for recipient in assignment.recipients
        if recipient.recipient_type == AssignmentRecipientType.GROUP.value
    ]
    if group_ids:
        member_ids = db.scalars(select(GroupMembership.user_id).where(GroupMembership.group_id.in_(group_ids))).all()
        user_ids.update(int(item) for item in member_ids)
    return {int(item) for item in user_ids}


def user_has_learning_assignment(db: Session, target_type: LearningAssignmentTargetType, target_id: int, user: User) -> bool:
    query = select(LearningAssignment).where(
        LearningAssignment.target_type == target_type.value,
        LearningAssignment.is_active.is_(True),
    )
    if target_type == LearningAssignmentTargetType.COURSE:
        query = query.where(LearningAssignment.course_id == target_id)
    else:
        query = query.where(LearningAssignment.test_config_id == target_id)
    for assignment in db.scalars(query).all():
        if user.id in user_ids_for_learning_assignment(db, assignment):
            return True
    return False


def user_can_access_course(db: Session, course: Course, user: User) -> bool:
    if has_access(db, user, "course.view_admin", AccessScopeType.COURSE, course.id):
        return True
    if course.status != CourseStatus.PUBLISHED.value:
        return False
    if course.visibility == CourseVisibility.PUBLIC.value:
        return True
    if course.visibility == CourseVisibility.ASSIGNMENT_ONLY.value:
        return user_has_learning_assignment(db, LearningAssignmentTargetType.COURSE, course.id, user)
    return False


def get_course_progress(db: Session, course: Course, user: User, *, create: bool = False) -> CourseProgress | None:
    progress = db.scalar(select(CourseProgress).where(CourseProgress.course_id == course.id, CourseProgress.user_id == user.id))
    if progress is None and create:
        progress = CourseProgress(course_id=course.id, user_id=user.id, status=LearningProgressStatus.IN_PROGRESS.value)
        db.add(progress)
        db.flush()
    return progress


def get_block_progress(db: Session, course: Course, block: CourseBlock, user: User, *, create: bool = False) -> CourseBlockProgress | None:
    progress = db.scalar(
        select(CourseBlockProgress).where(
            CourseBlockProgress.course_id == course.id,
            CourseBlockProgress.block_id == block.id,
            CourseBlockProgress.user_id == user.id,
        )
    )
    if progress is None and create:
        progress = CourseBlockProgress(course_id=course.id, block_id=block.id, user_id=user.id)
        db.add(progress)
        db.flush()
    return progress


def award_learning_xp(
    db: Session,
    user: User,
    *,
    event_type: str,
    xp: int,
    unique_key: str,
    course_id: int | None = None,
    block_id: int | None = None,
    test_config_id: int | None = None,
    attempt_id: int | None = None,
    metadata: dict | None = None,
) -> None:
    if xp <= 0 or db.scalar(select(LearningEvent).where(LearningEvent.unique_key == unique_key)) is not None:
        return
    db.add(
        LearningEvent(
            user_id=user.id,
            course_id=course_id,
            block_id=block_id,
            test_config_id=test_config_id,
            attempt_id=attempt_id,
            event_type=event_type,
            xp=int(xp),
            unique_key=unique_key,
            metadata_json=json.dumps(metadata or {}),
        )
    )


def issue_course_completion_awards(db: Session, course: Course, user: User, progress: CourseProgress) -> None:
    existing_types = {
        row.award_type
        for row in db.scalars(select(Award).where(Award.user_id == user.id, Award.course_id == course.id)).all()
    }
    title = course.title
    now = dt.datetime.utcnow()
    if bool(getattr(course, "certificate_enabled", False)) and AwardType.CERTIFICATE.value not in existing_types:
        db.add(
            Award(
                user_id=user.id,
                course_id=course.id,
                award_type=AwardType.CERTIFICATE.value,
                title=f"Certificate: {title}",
                public_visible=bool(user.show_public_awards),
            )
        )
        progress.certificate_awarded_at = progress.certificate_awarded_at or now
    if bool(getattr(course, "badge_enabled", True)) and AwardType.BADGE.value not in existing_types:
        db.add(
            Award(
                user_id=user.id,
                course_id=course.id,
                award_type=AwardType.BADGE.value,
                title=f"Badge: {title}",
                public_visible=bool(user.show_public_awards),
                asset_svg=default_badge_svg(title, 100),
            )
        )
        progress.badge_awarded_at = progress.badge_awarded_at or now


def course_block_is_locked(db: Session, course: Course, block: CourseBlock, user: User) -> bool:
    progress = get_course_progress(db, course, user)
    if block.gate_type == CourseGateType.AFTER_COMPLETION.value:
        return progress is None or progress.status != LearningProgressStatus.COMPLETED.value
    ordered = course_ordered_blocks(course)
    previous_required = [item for item in ordered if item.required and item.id != block.id]
    for item in ordered:
        if item.id == block.id:
            break
        if item.required:
            previous_progress = get_block_progress(db, course, item, user)
            if previous_progress is None or previous_progress.status != LearningProgressStatus.COMPLETED.value:
                return True
    return False


def refresh_course_completion(db: Session, course: Course, user: User) -> CourseProgress:
    progress = get_course_progress(db, course, user, create=True)
    required_blocks = required_course_blocks(course)
    completed = 0
    for block in required_blocks:
        block_progress = get_block_progress(db, course, block, user)
        if block_progress is not None and block_progress.status == LearningProgressStatus.COMPLETED.value:
            completed += 1
    percent = (completed / len(required_blocks) * 100) if required_blocks else 100.0
    progress.percent_complete = round(percent, 2)
    progress.updated_at = dt.datetime.utcnow()
    if percent >= 100:
        progress.status = LearningProgressStatus.COMPLETED.value
        if progress.completed_at is None:
            progress.completed_at = dt.datetime.utcnow()
        if not progress.xp_awarded:
            award_learning_xp(
                db,
                user,
                event_type="course_completed",
                xp=max(int(course.xp_reward or 0), 0),
                unique_key=f"course:{course.id}:complete:user:{user.id}",
                course_id=course.id,
            )
            progress.xp_awarded = True
        issue_course_completion_awards(db, course, user, progress)
    else:
        progress.status = LearningProgressStatus.IN_PROGRESS.value
    return progress


def serialize_course_progress(progress: CourseProgress | None) -> CourseProgressOut:
    if progress is None:
        return CourseProgressOut()
    return CourseProgressOut(
        status=LearningProgressStatus(progress.status),
        percent_complete=round(float(progress.percent_complete or 0.0), 2),
        enrollment_source=str(getattr(progress, "enrollment_source", "") or ""),
        assignment_id=getattr(progress, "assignment_id", None),
        deadline_at=getattr(progress, "deadline_at", None),
        last_activity_at=getattr(progress, "last_activity_at", None),
        started_at=progress.started_at,
        completed_at=progress.completed_at,
    )


def serialize_block_progress(progress: CourseBlockProgress | None) -> CourseBlockProgressOut:
    if progress is None:
        return CourseBlockProgressOut()
    return CourseBlockProgressOut(
        status=LearningProgressStatus(progress.status),
        progress_percent=round(float(progress.progress_percent or 0.0), 2),
        media_position_seconds=int(progress.media_position_seconds or 0),
        media_duration_seconds=int(progress.media_duration_seconds or 0),
        response_text=progress.response_text or "",
        violations=int(progress.violations or 0),
        completed_at=progress.completed_at,
        attempt_id=progress.attempt_id,
    )


def serialize_course(
    db: Session,
    course: Course,
    *,
    user: User | None = None,
    include_structure: bool = False,
) -> CourseOut:
    blocks = course_ordered_blocks(course)
    required_blocks_count = len([block for block in blocks if block.required])
    progress = get_course_progress(db, course, user) if user is not None else None
    origin = getattr(course, "content_origin", ContentOrigin.OFFICIAL.value) or ContentOrigin.OFFICIAL.value
    approval = getattr(course, "approval_status", ContentApprovalStatus.DRAFT.value) or ContentApprovalStatus.DRAFT.value
    chapters_out: list[CourseChapterOut] = []
    if include_structure:
        for chapter in sorted(course.chapters, key=lambda item: (int(item.position or 0), int(item.id or 0))):
            sections_out = []
            for section in sorted(chapter.sections, key=lambda item: (int(item.position or 0), int(item.id or 0))):
                blocks_out = []
                for block in sorted(section.blocks, key=lambda item: (int(item.position or 0), int(item.id or 0))):
                    block_progress = get_block_progress(db, course, block, user) if user is not None else None
                    locked = course_block_is_locked(db, course, block, user) if user is not None else False
                    blocks_out.append(
                        CourseBlockOut(
                            id=block.id,
                            section_id=section.id,
                            title=block.title,
                            description=str(getattr(block, "description", "") or ""),
                            block_type=CourseBlockType(block.block_type),
                            position=max(int(block.position or 1), 1),
                            required=bool(block.required),
                            content=parse_json_object(block.content_json),
                            estimated_minutes=max(int(getattr(block, "estimated_minutes", 0) or 0), 0),
                            alt_text=str(getattr(block, "alt_text", "") or ""),
                            transcript=str(getattr(block, "transcript", "") or ""),
                            source_label=str(getattr(block, "source_label", "") or ""),
                            rubric=parse_json_object(getattr(block, "rubric_json", "{}")),
                            completion_rule=str(getattr(block, "completion_rule", "") or "manual"),
                            asset=serialize_asset(block.asset),
                            external_url=block.external_url,
                            test_config=serialize_test_config(block.test_config) if block.test_config else None,
                            gate_type=CourseGateType(block.gate_type),
                            completion_threshold_percent=max(min(int(block.completion_threshold_percent or 95), 100), 1),
                            strict_media=bool(getattr(block, "strict_media", False)),
                            max_media_violations=max(int(block.max_media_violations or 0), 0),
                            xp_reward=max(int(block.xp_reward or 0), 0),
                            locked=locked,
                            progress=serialize_block_progress(block_progress),
                        )
                    )
                sections_out.append(
                    CourseSectionOut(
                        id=section.id,
                        chapter_id=chapter.id,
                        title=section.title,
                        description=str(getattr(section, "description", "") or ""),
                        estimated_minutes=max(int(getattr(section, "estimated_minutes", 0) or 0), 0),
                        position=max(int(section.position or 1), 1),
                        blocks=blocks_out,
                    )
                )
            chapters_out.append(
                CourseChapterOut(
                    id=chapter.id,
                    course_id=course.id,
                    title=chapter.title,
                    description=str(getattr(chapter, "description", "") or ""),
                    estimated_minutes=max(int(getattr(chapter, "estimated_minutes", 0) or 0), 0),
                    learning_objectives=[
                        str(item) for item in parse_json_list(getattr(chapter, "learning_objectives_json", "[]")) if str(item).strip()
                    ],
                    position=max(int(chapter.position or 1), 1),
                    sections=sections_out,
                )
            )
    return CourseOut(
        id=course.id,
        title=course.title,
        slug=course.slug,
        subtitle=str(getattr(course, "subtitle", "") or ""),
        summary=course.summary or "",
        level=str(getattr(course, "level", "") or ""),
        language=str(getattr(course, "language", "") or "English"),
        instructor_name=str(getattr(course, "instructor_name", "") or ""),
        estimated_minutes=max(int(getattr(course, "estimated_minutes", 0) or 0), 0),
        skills=[str(item) for item in parse_json_list(getattr(course, "skills_json", "[]")) if str(item).strip()],
        learning_objectives=[
            str(item) for item in parse_json_list(getattr(course, "learning_objectives_json", "[]")) if str(item).strip()
        ],
        status=CourseStatus(course.status),
        visibility=CourseVisibility(course.visibility),
        cover_url=course.cover_url or asset_url(db.get(Asset, course.cover_asset_id)) if course.cover_asset_id else course.cover_url,
        xp_reward=max(int(course.xp_reward or 0), 0),
        completion_badge_enabled=bool(course.completion_badge_enabled),
        certificate_enabled=bool(getattr(course, "certificate_enabled", False)),
        badge_enabled=bool(getattr(course, "badge_enabled", True)),
        strict_media=bool(course.strict_media),
        max_media_violations=max(int(course.max_media_violations or 0), 0),
        chapter_count=len(course.chapters),
        section_count=sum(len(chapter.sections) for chapter in course.chapters),
        block_count=len(blocks),
        required_block_count=required_blocks_count,
        created_by_id=getattr(course, "created_by_id", None),
        created_by_username=course.created_by.username if getattr(course, "created_by", None) else None,
        content_origin=ContentOrigin(origin),
        approval_status=ContentApprovalStatus(approval),
        official=origin == ContentOrigin.OFFICIAL.value,
        official_verified_by_id=getattr(course, "official_verified_by_id", None),
        official_verified_at=getattr(course, "official_verified_at", None),
        approved_revision_id=getattr(course, "approved_revision_id", None),
        progress=serialize_course_progress(progress) if user is not None else None,
        chapters=chapters_out,
    )


def course_snapshot_payload(db: Session, course: Course) -> dict:
    return serialize_course(db, course, include_structure=True).model_dump(mode="json")


def create_approved_course_revision(db: Session, course: Course, approver: User | None) -> CourseRevision:
    next_number = (db.scalar(select(func.max(CourseRevision.revision_number)).where(CourseRevision.course_id == course.id)) or 0) + 1
    revision = CourseRevision(
        course_id=course.id,
        revision_number=next_number,
        status=ContentApprovalStatus.PUBLISHED.value,
        snapshot_json=json.dumps(course_snapshot_payload(db, course)),
        created_by_id=course.created_by_id,
        approved_by_id=approver.id if approver else None,
        approved_at=dt.datetime.utcnow(),
    )
    db.add(revision)
    db.flush()
    course.approved_revision_id = revision.id
    return revision


def serialize_course_for_learner(
    db: Session,
    course: Course,
    *,
    user: User,
    include_structure: bool,
) -> CourseOut:
    use_snapshot = (
        course.status == CourseStatus.PUBLISHED.value
        and course.approved_revision_id is not None
        and course.approval_status == ContentApprovalStatus.CHANGES_PENDING.value
    )
    if use_snapshot:
        revision = db.get(CourseRevision, course.approved_revision_id)
        if revision is not None:
            data = parse_json_object(revision.snapshot_json)
            if not include_structure:
                data["chapters"] = []
            progress = get_course_progress(db, course, user)
            data["progress"] = serialize_course_progress(progress).model_dump(mode="json")
            return CourseOut.model_validate(data)
    return serialize_course(db, course, user=user, include_structure=include_structure)


def mark_course_changed_after_publication(course: Course) -> None:
    if course.status == CourseStatus.PUBLISHED.value and course.approval_status == ContentApprovalStatus.PUBLISHED.value:
        course.approval_status = ContentApprovalStatus.CHANGES_PENDING.value


def mark_assessment_changed_after_publication(config: TestConfig) -> None:
    if config.status == TestConfigStatus.ACTIVE.value and config.approval_status == ContentApprovalStatus.PUBLISHED.value:
        config.approval_status = ContentApprovalStatus.CHANGES_PENDING.value


def can_manage_target_user(current_user: User, target_user: User) -> bool:
    if target_user.role == UserRole.SUPER_ADMIN.value and current_user.role != UserRole.SUPER_ADMIN.value:
        return False
    return True


def user_has_any_scope_permission(db: Session, user: User, scope_type: AccessScopeType, scope_id: int, permissions: set[str]) -> bool:
    return any(has_access(db, user, permission, scope_type, scope_id) for permission in permissions)


def user_can_view_admin_course(db: Session, user: User, course: Course) -> bool:
    return user_has_any_scope_permission(
        db,
        user,
        AccessScopeType.COURSE,
        course.id,
        {"course.view_admin", "course.edit", "course.submit_for_approval", "course.approve_publish", "course.publish", "course.view_results"},
    )


def user_can_view_admin_assessment(db: Session, user: User, config: TestConfig) -> bool:
    return user_has_any_scope_permission(
        db,
        user,
        AccessScopeType.ASSESSMENT,
        config.id,
        {
            "assessment.view_admin",
            "assessment.edit",
            "assessment.submit_for_approval",
            "assessment.approve_publish",
            "assessment.publish",
            "assessment.review_attempts",
            "assessment.grade",
            "assessment.view_results",
        },
    )


def require_course_permission(db: Session, user: User, permission: str, course: Course | int) -> Course:
    target = db.get(Course, course) if isinstance(course, int) else course
    if target is None:
        raise HTTPException(status_code=404, detail="Course not found.")
    require_access(db, user, permission, AccessScopeType.COURSE, target.id)
    return target


def require_assessment_permission(db: Session, user: User, permission: str, config: TestConfig | int) -> TestConfig:
    target = db.get(TestConfig, config) if isinstance(config, int) else config
    if target is None:
        raise HTTPException(status_code=404, detail="Test config not found.")
    require_access(db, user, permission, AccessScopeType.ASSESSMENT, target.id)
    return target


def course_for_chapter(chapter: CourseChapter | None) -> Course:
    if chapter is None:
        raise HTTPException(status_code=404, detail="Chapter not found.")
    return chapter.course


def course_for_section(section: CourseSection | None) -> Course:
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found.")
    return section.chapter.course


def course_for_block(block: CourseBlock | None) -> Course:
    if block is None:
        raise HTTPException(status_code=404, detail="Block not found.")
    return block.section.chapter.course


def build_user_admin_stats(db: Session, user: User) -> UserAdminStatsOut:
    attempts = db.scalars(select(Attempt).where(Attempt.user_id == user.id).order_by(Attempt.id.desc())).all()
    finalized_attempts = [item for item in attempts if item.status != AttemptStatus.IN_PROGRESS.value]
    tests_done = len(finalized_attempts)
    passed_tests = len([item for item in finalized_attempts if item.passed and not item.disqualified and not attempt_is_abandoned(item)])
    disqualified_tests = len([item for item in finalized_attempts if item.disqualified])
    abandoned_tests = len([item for item in finalized_attempts if attempt_is_abandoned(item)])
    failed_tests = len([
        item
        for item in finalized_attempts
        if not item.passed and not item.disqualified and not attempt_is_abandoned(item)
    ])
    success_rate = (passed_tests / tests_done * 100) if tests_done else 0.0

    config_ids = {item.test_config_id for item in attempts}
    config_map = {}
    if config_ids:
        configs = db.scalars(select(TestConfig).where(TestConfig.id.in_(config_ids))).all()
        config_map = {config.id: config for config in configs}

    attempt_rows = []
    for item in attempts:
        config = config_map.get(item.test_config_id)
        max_score = question_max_score(item)
        success_percent = 0.0 if item.disqualified or attempt_is_abandoned(item) else ((item.score / max_score * 100) if max_score else 0.0)
        attempt_rows.append(
            AttemptAdminOut(
                id=item.id,
                status=item.status,
                score=item.score,
                total_questions=item.total_questions,
                max_score=max_score,
                success_percent=round(success_percent, 2),
                cheat_violations=int(item.cheat_violations or 0),
                passed=item.passed,
                disqualified=bool(item.disqualified),
                abandoned=attempt_is_abandoned(item),
                started_at=item.started_at,
                ended_at=item.ended_at,
                topic_name=config.topic_name if config else "Unknown",
                level_name=config.level_name if config else "Unknown",
            )
        )

    return UserAdminStatsOut(
        user=serialize_user(user),
        tests_done=tests_done,
        passed_tests=passed_tests,
        failed_tests=failed_tests,
        disqualified_tests=disqualified_tests,
        abandoned_tests=abandoned_tests,
        success_rate_percent=round(success_rate, 2),
        attempts=attempt_rows,
    )


def serialize_social_comment(comment: TestComment, user: User | None) -> SocialCommentOut:
    return SocialCommentOut(
        id=comment.id,
        test_config_id=comment.test_config_id,
        user_id=comment.user_id,
        username=user.username if user else "unknown",
        role=UserRole(user.role) if user else UserRole.USER,
        content=comment.content,
        created_at=comment.created_at,
    )


def serialize_learning_assignment(db: Session, assignment: LearningAssignment, user: User | None = None) -> LearningAssignmentOut:
    user_ids = [
        int(recipient.recipient_id)
        for recipient in assignment.recipients
        if recipient.recipient_type == AssignmentRecipientType.USER.value
    ]
    group_ids = [
        int(recipient.recipient_id)
        for recipient in assignment.recipients
        if recipient.recipient_type == AssignmentRecipientType.GROUP.value
    ]
    course = db.get(Course, assignment.course_id) if assignment.course_id else None
    config = db.get(TestConfig, assignment.test_config_id) if assignment.test_config_id else None
    can_start = bool(assignment.is_active)
    if user is not None and assignment.deadline_at and assignment.deadline_at < dt.datetime.utcnow():
        can_start = False
    return LearningAssignmentOut(
        id=assignment.id,
        target_type=LearningAssignmentTargetType(assignment.target_type),
        course=serialize_course(db, course, user=user, include_structure=False) if course else None,
        test_config=serialize_test_config(config) if config else None,
        title=assignment.title,
        deadline_at=assignment.deadline_at,
        required=bool(assignment.required),
        pass_required=bool(assignment.pass_required),
        consume_credits=bool(assignment.consume_credits),
        is_active=bool(assignment.is_active),
        user_ids=sorted(user_ids),
        group_ids=sorted(group_ids),
        can_start=can_start,
    )


def current_user_learning_assignments(db: Session, user: User) -> list[LearningAssignmentOut]:
    assignments = db.scalars(select(LearningAssignment).where(LearningAssignment.is_active.is_(True)).order_by(LearningAssignment.id.desc())).all()
    output = []
    for assignment in assignments:
        if user.id not in user_ids_for_learning_assignment(db, assignment):
            continue
        output.append(serialize_learning_assignment(db, assignment, user=user))
    return output


def course_readiness_items(db: Session, course: Course) -> list[CourseReadinessItemOut]:
    blocks = course_ordered_blocks(course)
    required_blocks = [block for block in blocks if block.required]
    items = [
        CourseReadinessItemOut(
            key="metadata",
            label="Course overview is ready",
            ok=bool(course.title.strip() and (course.summary or course.subtitle or course.learning_objectives_json != "[]")),
            detail="Add a subtitle, summary, skills, or objectives for the learner course page.",
        ),
        CourseReadinessItemOut(
            key="content",
            label="Course has learning content",
            ok=bool(blocks),
            detail="Add at least one course item.",
        ),
        CourseReadinessItemOut(
            key="required",
            label="Required path is defined",
            ok=bool(required_blocks),
            detail="Mark at least one item as required so completion is meaningful.",
        ),
    ]
    empty_required = [
        block.title
        for block in required_blocks
        if block.block_type == CourseBlockType.RICH_TEXT.value and not parse_json_object(block.content_json).get("html")
    ]
    items.append(
        CourseReadinessItemOut(
            key="empty_required",
            label="Required lessons have content",
            ok=not empty_required,
            detail=", ".join(empty_required[:4]) if empty_required else "",
        )
    )
    media_missing = [
        block.title
        for block in blocks
        if block.block_type in {CourseBlockType.IMAGE.value, CourseBlockType.VIDEO.value, CourseBlockType.FILE.value}
        and not block.asset_id
        and not block.external_url
    ]
    items.append(
        CourseReadinessItemOut(
            key="media",
            label="Media and files have sources",
            ok=not media_missing,
            detail=", ".join(media_missing[:4]) if media_missing else "",
        )
    )
    image_alt_missing = [
        block.title
        for block in blocks
        if block.block_type == CourseBlockType.IMAGE.value and not str(getattr(block, "alt_text", "") or "").strip()
    ]
    items.append(
        CourseReadinessItemOut(
            key="image_alt",
            label="Images have alt text",
            ok=not image_alt_missing,
            detail=", ".join(image_alt_missing[:4]) if image_alt_missing else "",
        )
    )
    unpublished_assessments = []
    for block in blocks:
        if block.block_type != CourseBlockType.ASSESSMENT.value:
            continue
        config = db.get(TestConfig, block.test_config_id or 0)
        if config is None or config.published_version_id is None:
            unpublished_assessments.append(block.title)
    items.append(
        CourseReadinessItemOut(
            key="assessments",
            label="Assessment items are published",
            ok=not unpublished_assessments,
            detail=", ".join(unpublished_assessments[:4]) if unpublished_assessments else "",
        )
    )
    external_missing = [
        block.title
        for block in blocks
        if block.block_type in {CourseBlockType.LINK.value, CourseBlockType.EXTERNAL_TOOL.value} and not block.external_url
    ]
    items.append(
        CourseReadinessItemOut(
            key="links",
            label="Links and external tools have URLs",
            ok=not external_missing,
            detail=", ".join(external_missing[:4]) if external_missing else "",
        )
    )
    return items


def course_readiness(db: Session, course: Course) -> CourseReadinessOut:
    items = course_readiness_items(db, course)
    return CourseReadinessOut(course_id=course.id, ready=all(item.ok for item in items), items=items)


def assigned_user_ids_for_course(db: Session, course_id: int) -> set[int]:
    user_ids: set[int] = set()
    assignments = db.scalars(
        select(LearningAssignment).where(
            LearningAssignment.target_type == LearningAssignmentTargetType.COURSE.value,
            LearningAssignment.course_id == course_id,
            LearningAssignment.is_active.is_(True),
        )
    ).all()
    for assignment in assignments:
        user_ids.update(user_ids_for_learning_assignment(db, assignment))
    return user_ids


def course_learner_rows(db: Session, course: Course) -> list[CourseLearnerOut]:
    progress_rows = db.scalars(select(CourseProgress).where(CourseProgress.course_id == course.id)).all()
    user_ids = {row.user_id for row in progress_rows}
    user_ids.update(assigned_user_ids_for_course(db, course.id))
    if not user_ids:
        return []
    users = db.scalars(select(User).where(User.id.in_(user_ids))).all()
    user_map = {user.id: user for user in users}
    progress_map = {row.user_id: row for row in progress_rows}
    now = dt.datetime.utcnow()
    rows: list[CourseLearnerOut] = []
    for user_id in sorted(user_ids):
        user = user_map.get(user_id)
        if user is None:
            continue
        progress = progress_map.get(user_id)
        status_value = progress.status if progress else LearningProgressStatus.NOT_STARTED.value
        deadline_at = getattr(progress, "deadline_at", None) if progress else None
        overdue = bool(deadline_at and deadline_at < now and status_value != LearningProgressStatus.COMPLETED.value)
        rows.append(
            CourseLearnerOut(
                user_id=user.id,
                username=user.username,
                email=user.email,
                status=LearningProgressStatus(status_value),
                percent_complete=round(float(progress.percent_complete or 0.0), 2) if progress else 0.0,
                enrollment_source=str(getattr(progress, "enrollment_source", "") or ("assignment" if user_id in assigned_user_ids_for_course(db, course.id) else "")),
                deadline_at=deadline_at,
                started_at=progress.started_at if progress else None,
                completed_at=progress.completed_at if progress else None,
                last_activity_at=getattr(progress, "last_activity_at", None) if progress else None,
                overdue=overdue,
            )
        )
    return rows


def course_analytics(db: Session, course: Course) -> CourseAnalyticsOut:
    learners = course_learner_rows(db, course)
    progress_rows = db.scalars(select(CourseProgress).where(CourseProgress.course_id == course.id)).all()
    block_progress_rows = db.scalars(select(CourseBlockProgress).where(CourseBlockProgress.course_id == course.id)).all()
    blocks = {block.id: block for block in course_ordered_blocks(course)}
    attempts = []
    attempt_ids = {row.attempt_id for row in block_progress_rows if row.attempt_id}
    if attempt_ids:
        attempts = db.scalars(select(Attempt).where(Attempt.id.in_(attempt_ids))).all()
    completed_attempts = [attempt for attempt in attempts if attempt.status != AttemptStatus.IN_PROGRESS.value]
    passed_attempts = [attempt for attempt in completed_attempts if attempt.passed and not attempt.disqualified]
    item_engagement = []
    for block_id, block in blocks.items():
        rows = [row for row in block_progress_rows if row.block_id == block_id]
        item_engagement.append(
            {
                "block_id": block_id,
                "title": block.title,
                "type": block.block_type,
                "started": len(rows),
                "completed": len([row for row in rows if row.status == LearningProgressStatus.COMPLETED.value]),
            }
        )
    stuck_blocks = sorted(
        [item for item in item_engagement if item["started"] and item["completed"] < item["started"]],
        key=lambda item: (item["started"] - item["completed"], item["started"]),
        reverse=True,
    )[:8]
    enrolled = len(learners)
    completed = len([row for row in progress_rows if row.status == LearningProgressStatus.COMPLETED.value])
    in_progress = len([row for row in progress_rows if row.status == LearningProgressStatus.IN_PROGRESS.value])
    not_started = max(enrolled - len(progress_rows), 0)
    average_progress = round(sum(float(row.percent_complete or 0.0) for row in progress_rows) / len(progress_rows), 2) if progress_rows else 0.0
    return CourseAnalyticsOut(
        course_id=course.id,
        enrolled=enrolled,
        not_started=not_started,
        in_progress=in_progress,
        completed=completed,
        average_progress=average_progress,
        overdue=len([row for row in learners if row.overdue]),
        assessment_pass_rate=round((len(passed_attempts) / len(completed_attempts) * 100), 2) if completed_attempts else 0.0,
        stuck_blocks=stuck_blocks,
        item_engagement=item_engagement,
    )


def learning_leaderboard(db: Session, limit: int = 25) -> list[LearningLeaderboardOut]:
    xp_rows = db.execute(
        select(LearningEvent.user_id, func.coalesce(func.sum(LearningEvent.xp), 0))
        .group_by(LearningEvent.user_id)
        .order_by(func.coalesce(func.sum(LearningEvent.xp), 0).desc())
        .limit(limit)
    ).all()
    if not xp_rows:
        return []
    user_ids = [int(row[0]) for row in xp_rows]
    users = db.scalars(select(User).where(User.id.in_(user_ids))).all()
    user_map = {user.id: user for user in users}
    completed_courses = {
        int(row[0]): int(row[1])
        for row in db.execute(
            select(CourseProgress.user_id, func.count(CourseProgress.id))
            .where(CourseProgress.status == LearningProgressStatus.COMPLETED.value, CourseProgress.user_id.in_(user_ids))
            .group_by(CourseProgress.user_id)
        ).all()
    }
    completed_blocks = {
        int(row[0]): int(row[1])
        for row in db.execute(
            select(CourseBlockProgress.user_id, func.count(CourseBlockProgress.id))
            .where(CourseBlockProgress.status == LearningProgressStatus.COMPLETED.value, CourseBlockProgress.user_id.in_(user_ids))
            .group_by(CourseBlockProgress.user_id)
        ).all()
    }
    passed_assessments = {
        int(row[0]): int(row[1])
        for row in db.execute(
            select(Attempt.user_id, func.count(Attempt.id))
            .where(Attempt.user_id.in_(user_ids), Attempt.passed.is_(True), Attempt.status != AttemptStatus.IN_PROGRESS.value)
            .group_by(Attempt.user_id)
        ).all()
    }
    output = []
    for user_id, xp in xp_rows:
        user = user_map.get(int(user_id))
        if user is None:
            continue
        output.append(
            LearningLeaderboardOut(
                user_id=user.id,
                username=user.username,
                xp=int(xp or 0),
                completed_courses=completed_courses.get(user.id, 0),
                completed_blocks=completed_blocks.get(user.id, 0),
                passed_assessments=passed_assessments.get(user.id, 0),
            )
        )
    return output


def build_social_dashboard(db: Session, current_user: User) -> SocialDashboardOut:
    tests = db.scalars(
        select(TestConfig)
        .where(
            TestConfig.is_active.is_(True),
            TestConfig.status == TestConfigStatus.ACTIVE.value,
            TestConfig.published_version_id.is_not(None),
            TestConfig.assessment_visibility == AssessmentVisibility.PUBLIC.value,
        )
        .order_by(TestConfig.topic_name.asc(), TestConfig.level_name.asc())
    ).all()
    tests_out = [serialize_test_config(item) for item in tests]
    courses = db.scalars(
        select(Course)
        .where(
            Course.status == CourseStatus.PUBLISHED.value,
            Course.visibility == CourseVisibility.PUBLIC.value,
        )
        .order_by(Course.title.asc())
    ).all()
    courses_out = [serialize_course(db, course, user=current_user, include_structure=False) for course in courses]

    following_ids = db.scalars(
        select(UserFollow.following_id).where(UserFollow.follower_id == current_user.id)
    ).all()
    following_user_ids = [int(item) for item in following_ids]

    recent_attempts = db.scalars(
        select(Attempt)
        .where(Attempt.status != AttemptStatus.IN_PROGRESS.value)
        .order_by(Attempt.ended_at.desc(), Attempt.id.desc())
        .limit(50)
    ).all()
    user_ids_from_attempts = {item.user_id for item in recent_attempts}
    config_ids_from_attempts = {item.test_config_id for item in recent_attempts}

    user_map = {}
    if user_ids_from_attempts:
        users = db.scalars(select(User).where(User.id.in_(user_ids_from_attempts))).all()
        user_map = {item.id: item for item in users}

    config_map = {}
    if config_ids_from_attempts:
        configs = db.scalars(select(TestConfig).where(TestConfig.id.in_(config_ids_from_attempts))).all()
        config_map = {item.id: item for item in configs}

    recent_results = []
    for attempt in recent_attempts:
        user = user_map.get(attempt.user_id)
        config = config_map.get(attempt.test_config_id)
        if user is None or config is None:
            continue
        total = question_max_score(attempt)
        success_percent = 0.0 if attempt.disqualified or attempt_is_abandoned(attempt) else (attempt.score / total) * 100
        recent_results.append(
            SocialResultOut(
                attempt_id=attempt.id,
                user_id=user.id,
                username=user.username,
                role=UserRole(user.role),
                topic_name=config.topic_name,
                level_name=config.level_name,
                passing_percent=config.passing_percent,
                score=attempt.score,
                total_questions=attempt.total_questions,
                max_score=total,
                passed=bool(attempt.passed and not attempt.disqualified and not attempt_is_abandoned(attempt)),
                disqualified=bool(attempt.disqualified),
                abandoned=attempt_is_abandoned(attempt),
                success_percent=round(success_percent, 2),
                ended_at=attempt.ended_at,
            )
        )

    now = dt.datetime.utcnow()
    active_cutoff = now - dt.timedelta(days=30)
    active_ids = db.scalars(
        select(Attempt.user_id)
        .where(Attempt.started_at >= active_cutoff)
        .group_by(Attempt.user_id)
    ).all()
    active_user_ids = set(int(item) for item in active_ids)
    if current_user.id not in active_user_ids:
        active_user_ids.add(current_user.id)

    active_users = []
    if active_user_ids:
        users = db.scalars(
            select(User).where(User.id.in_(active_user_ids), User.is_active.is_(True)).order_by(User.username.asc())
        ).all()
        follower_counts = {
            int(row[0]): int(row[1])
            for row in db.execute(
                select(UserFollow.following_id, func.count(UserFollow.follower_id))
                .where(UserFollow.following_id.in_(active_user_ids))
                .group_by(UserFollow.following_id)
            ).all()
        }
        attempts_by_user = {
            int(row[0]): int(row[1])
            for row in db.execute(
                select(Attempt.user_id, func.count(Attempt.id))
                .where(Attempt.user_id.in_(active_user_ids), Attempt.status != AttemptStatus.IN_PROGRESS.value)
                .group_by(Attempt.user_id)
            ).all()
        }
        passed_by_user = {
            int(row[0]): int(row[1])
            for row in db.execute(
                select(Attempt.user_id, func.count(Attempt.id))
                .where(
                    Attempt.user_id.in_(active_user_ids),
                    Attempt.status != AttemptStatus.IN_PROGRESS.value,
                    Attempt.status != AttemptStatus.ABANDONED.value,
                    Attempt.passed.is_(True),
                    Attempt.disqualified.is_(False),
                )
                .group_by(Attempt.user_id)
            ).all()
        }

        for user in users:
            tests_done = attempts_by_user.get(user.id, 0)
            passed = passed_by_user.get(user.id, 0)
            success_rate = (passed / tests_done * 100) if tests_done else 0.0
            active_users.append(
                SocialActiveUserOut(
                    id=user.id,
                    username=user.username,
                    role=UserRole(user.role),
                    tests_done=tests_done,
                    success_rate_percent=round(success_rate, 2),
                    follower_count=follower_counts.get(user.id, 0),
                )
            )
        active_users.sort(key=lambda item: (-item.tests_done, item.username.lower()))

    return SocialDashboardOut(
        tests=tests_out,
        courses=courses_out,
        active_users=active_users[:30],
        recent_results=recent_results,
        following_user_ids=following_user_ids,
        assignments=current_user_assignments(db, current_user),
        learning_assignments=current_user_learning_assignments(db, current_user),
        leaderboard=learning_leaderboard(db, 10),
    )


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    bad_auth = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = int(payload.get("sub", "0"))
    except Exception as error:
        raise bad_auth from error
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise bad_auth
    return user


app = FastAPI(
    title="Learning Platform API",
    description=(
        "Central API for web learning clients. "
        "Includes users, courses, reusable assessments, media-backed learning, assignments, XP, and profile stats."
    ),
    version="3.0.0",
)


def ensure_schema_columns() -> None:
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())
    if "test_configs" not in table_names or "questions" not in table_names or "attempts" not in table_names:
        return

    config_columns = {column["name"] for column in inspector.get_columns("test_configs")}
    question_columns = {column["name"] for column in inspector.get_columns("questions")}
    attempt_columns = {column["name"] for column in inspector.get_columns("attempts")}
    user_columns = {column["name"] for column in inspector.get_columns("users")} if "users" in table_names else set()
    with engine.begin() as connection:
        if "profile_public" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN profile_public BOOLEAN NOT NULL DEFAULT FALSE"))
        if "profile_picture_url" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN profile_picture_url VARCHAR(500)"))
        if "show_public_awards" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN show_public_awards BOOLEAN NOT NULL DEFAULT FALSE"))
        if "public_profile_headline" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_headline VARCHAR(160)"))
        if "public_profile_bio" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_bio TEXT"))
        if "public_profile_background_url" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_background_url VARCHAR(800)"))
        if "public_profile_page_background_url" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_page_background_url VARCHAR(800)"))
        if "public_profile_accent_color" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_accent_color VARCHAR(20)"))
        if "public_profile_page_background_color" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_page_background_color VARCHAR(20)"))
        if "public_profile_panel_color" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_panel_color VARCHAR(20)"))
        if "public_profile_text_color" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_text_color VARCHAR(20)"))
        if "public_profile_muted_color" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_muted_color VARCHAR(20)"))
        if "public_profile_border_color" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_border_color VARCHAR(20)"))
        if "public_profile_success_color" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_success_color VARCHAR(20)"))
        if "public_profile_failure_color" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_failure_color VARCHAR(20)"))
        if "public_profile_warning_color" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_warning_color VARCHAR(20)"))
        if "public_profile_banner_overlay_color" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_banner_overlay_color VARCHAR(20)"))
        if "public_profile_panel_opacity" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_panel_opacity INTEGER NOT NULL DEFAULT 94"))
        if "public_profile_block_opacity" not in user_columns:
            connection.execute(text(f"ALTER TABLE users ADD COLUMN public_profile_block_opacity INTEGER NOT NULL DEFAULT {PUBLIC_PROFILE_NUMERIC_DEFAULTS['public_profile_block_opacity']}"))
        if "public_profile_background_dim" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_background_dim INTEGER NOT NULL DEFAULT 60"))
        if "public_profile_background_blur" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_background_blur INTEGER NOT NULL DEFAULT 0"))
        if "public_profile_banner_height" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_banner_height INTEGER NOT NULL DEFAULT 160"))
        if "public_profile_banner_opacity" not in user_columns:
            connection.execute(text(f"ALTER TABLE users ADD COLUMN public_profile_banner_opacity INTEGER NOT NULL DEFAULT {PUBLIC_PROFILE_NUMERIC_DEFAULTS['public_profile_banner_opacity']}"))
        if "public_profile_banner_depth" not in user_columns:
            connection.execute(text(f"ALTER TABLE users ADD COLUMN public_profile_banner_depth INTEGER NOT NULL DEFAULT {PUBLIC_PROFILE_NUMERIC_DEFAULTS['public_profile_banner_depth']}"))
        if "public_profile_card_radius" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_card_radius INTEGER NOT NULL DEFAULT 8"))
        if "public_profile_content_width" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_content_width INTEGER NOT NULL DEFAULT 1120"))
        if "public_profile_section_gap" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_section_gap INTEGER NOT NULL DEFAULT 18"))
        if "public_profile_avatar_shape" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_avatar_shape VARCHAR(20) NOT NULL DEFAULT 'circle'"))
        if "public_profile_animation_style" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_animation_style VARCHAR(20) NOT NULL DEFAULT 'none'"))
        if "public_profile_section_order" not in user_columns:
            connection.execute(text(f"ALTER TABLE users ADD COLUMN public_profile_section_order VARCHAR(240) NOT NULL DEFAULT '{PUBLIC_PROFILE_DEFAULT_SECTION_ORDER}'"))
        if "public_profile_section_layout" not in user_columns:
            default_section_layout = PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT.replace("'", "''")
            connection.execute(text(f"ALTER TABLE users ADD COLUMN public_profile_section_layout TEXT NOT NULL DEFAULT '{default_section_layout}'"))
        if "public_profile_show_avatar" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_avatar BOOLEAN NOT NULL DEFAULT TRUE"))
        if "public_profile_show_banner" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_banner BOOLEAN NOT NULL DEFAULT TRUE"))
        if "public_profile_show_bio" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_bio BOOLEAN NOT NULL DEFAULT TRUE"))
        if "public_profile_show_stats" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_stats BOOLEAN NOT NULL DEFAULT TRUE"))
        if "public_profile_show_score" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_score BOOLEAN NOT NULL DEFAULT TRUE"))
            if "public_profile_show_stats" in user_columns:
                connection.execute(text("UPDATE users SET public_profile_show_score = public_profile_show_stats"))
        if "public_profile_show_outcomes" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_outcomes BOOLEAN NOT NULL DEFAULT TRUE"))
            if "public_profile_show_stats" in user_columns:
                connection.execute(text("UPDATE users SET public_profile_show_outcomes = public_profile_show_stats"))
        if "public_profile_show_totals" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_totals BOOLEAN NOT NULL DEFAULT TRUE"))
            if "public_profile_show_stats" in user_columns:
                connection.execute(text("UPDATE users SET public_profile_show_totals = public_profile_show_stats"))
        if "public_profile_show_topics" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_topics BOOLEAN NOT NULL DEFAULT TRUE"))
        if "public_profile_show_recent" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_recent BOOLEAN NOT NULL DEFAULT TRUE"))
        if "public_profile_recent_attempts_limit" not in user_columns:
            connection.execute(text(f"ALTER TABLE users ADD COLUMN public_profile_recent_attempts_limit INTEGER NOT NULL DEFAULT {PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT}"))
        if "public_profile_show_weekly" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_weekly BOOLEAN NOT NULL DEFAULT TRUE"))
        if "public_profile_show_email" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_email BOOLEAN NOT NULL DEFAULT FALSE"))
        if "public_profile_show_role" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN public_profile_show_role BOOLEAN NOT NULL DEFAULT TRUE"))
        if "questions_per_attempt" not in config_columns:
            connection.execute(text("ALTER TABLE test_configs ADD COLUMN questions_per_attempt INTEGER NOT NULL DEFAULT 0"))
        if "shuffle_options" not in config_columns:
            connection.execute(text("ALTER TABLE test_configs ADD COLUMN shuffle_options BOOLEAN NOT NULL DEFAULT TRUE"))
        if "max_cheat_violations" not in config_columns:
            connection.execute(
                text(
                    f"ALTER TABLE test_configs ADD COLUMN max_cheat_violations INTEGER NOT NULL DEFAULT {MAX_CHEAT_VIOLATIONS}"
                )
            )
        if "status" not in config_columns:
            connection.execute(text("ALTER TABLE test_configs ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'active'"))
        if "published_version_id" not in config_columns:
            connection.execute(text("ALTER TABLE test_configs ADD COLUMN published_version_id INTEGER"))
        if "updated_at" not in config_columns:
            connection.execute(text("ALTER TABLE test_configs ADD COLUMN updated_at TIMESTAMP"))
        for column_name, default_value in {
            "review_show_section_breakdown": "TRUE",
            "review_show_wrong_answers": "TRUE",
            "review_show_correct_answers": "TRUE",
            "review_show_open_answers": "TRUE",
            "review_show_time_spent": "TRUE",
            "certificate_enabled": "FALSE",
            "badge_enabled": "FALSE",
        }.items():
            if column_name not in config_columns:
                connection.execute(text(f"ALTER TABLE test_configs ADD COLUMN {column_name} BOOLEAN NOT NULL DEFAULT {default_value}"))
        if "badge_threshold_percent" not in config_columns:
            connection.execute(text("ALTER TABLE test_configs ADD COLUMN badge_threshold_percent FLOAT NOT NULL DEFAULT 90.0"))
        if "badge_asset" not in config_columns:
            connection.execute(text("ALTER TABLE test_configs ADD COLUMN badge_asset TEXT"))
        if "assessment_visibility" not in config_columns:
            connection.execute(text("ALTER TABLE test_configs ADD COLUMN assessment_visibility VARCHAR(30) NOT NULL DEFAULT 'public'"))
        for column_name, ddl in {
            "created_by_id": "INTEGER",
            "content_origin": "VARCHAR(30) NOT NULL DEFAULT 'official'",
            "approval_status": "VARCHAR(30) NOT NULL DEFAULT 'draft'",
            "submitted_for_approval_at": "TIMESTAMP",
            "approved_by_id": "INTEGER",
            "approved_at": "TIMESTAMP",
            "rejected_by_id": "INTEGER",
            "rejected_at": "TIMESTAMP",
            "rejection_note": "TEXT NOT NULL DEFAULT ''",
            "official_verified_by_id": "INTEGER",
            "official_verified_at": "TIMESTAMP",
        }.items():
            if column_name not in config_columns:
                connection.execute(text(f"ALTER TABLE test_configs ADD COLUMN {column_name} {ddl}"))
        if "question_type" not in question_columns:
            connection.execute(
                text("ALTER TABLE questions ADD COLUMN question_type VARCHAR(30) NOT NULL DEFAULT 'one_answer'")
            )
        if "points" not in question_columns:
            connection.execute(text("ALTER TABLE questions ADD COLUMN points INTEGER NOT NULL DEFAULT 1"))
        if "section_id" not in question_columns:
            connection.execute(text("ALTER TABLE questions ADD COLUMN section_id INTEGER"))
        if "current_version_id" not in question_columns:
            connection.execute(text("ALTER TABLE questions ADD COLUMN current_version_id INTEGER"))
        if "created_at" not in question_columns:
            connection.execute(text("ALTER TABLE questions ADD COLUMN created_at TIMESTAMP"))
        if "updated_at" not in question_columns:
            connection.execute(text("ALTER TABLE questions ADD COLUMN updated_at TIMESTAMP"))
        if "max_score" not in attempt_columns:
            connection.execute(text("ALTER TABLE attempts ADD COLUMN max_score INTEGER NOT NULL DEFAULT 0"))
            connection.execute(text("UPDATE attempts SET max_score = total_questions WHERE max_score = 0"))
        if "question_variants_json" not in attempt_columns:
            connection.execute(text("ALTER TABLE attempts ADD COLUMN question_variants_json TEXT NOT NULL DEFAULT '{}'"))
        if "cheat_violations" not in attempt_columns:
            connection.execute(text("ALTER TABLE attempts ADD COLUMN cheat_violations INTEGER NOT NULL DEFAULT 0"))
        if "disqualified" not in attempt_columns:
            connection.execute(text("ALTER TABLE attempts ADD COLUMN disqualified BOOLEAN NOT NULL DEFAULT FALSE"))
        if "test_version_id" not in attempt_columns:
            connection.execute(text("ALTER TABLE attempts ADD COLUMN test_version_id INTEGER"))
        if "assignment_id" not in attempt_columns:
            connection.execute(text("ALTER TABLE attempts ADD COLUMN assignment_id INTEGER"))
        if "legacy_summary_only" not in attempt_columns:
            connection.execute(text("ALTER TABLE attempts ADD COLUMN legacy_summary_only BOOLEAN NOT NULL DEFAULT FALSE"))
        if "test_versions" in table_names:
            version_columns = {column["name"] for column in inspector.get_columns("test_versions")}
            if "assessment_visibility" not in version_columns:
                connection.execute(text("ALTER TABLE test_versions ADD COLUMN assessment_visibility VARCHAR(30) NOT NULL DEFAULT 'public'"))
        if "courses" in table_names:
            course_columns = {column["name"] for column in inspector.get_columns("courses")}
            for column_name, ddl in {
                "subtitle": "VARCHAR(260) NOT NULL DEFAULT ''",
                "level": "VARCHAR(80) NOT NULL DEFAULT ''",
                "language": "VARCHAR(80) NOT NULL DEFAULT 'English'",
                "instructor_name": "VARCHAR(160) NOT NULL DEFAULT ''",
                "estimated_minutes": "INTEGER NOT NULL DEFAULT 0",
                "skills_json": "TEXT NOT NULL DEFAULT '[]'",
                "learning_objectives_json": "TEXT NOT NULL DEFAULT '[]'",
                "certificate_enabled": "BOOLEAN NOT NULL DEFAULT FALSE",
                "badge_enabled": "BOOLEAN NOT NULL DEFAULT TRUE",
                "created_by_id": "INTEGER",
                "content_origin": "VARCHAR(30) NOT NULL DEFAULT 'official'",
                "approval_status": "VARCHAR(30) NOT NULL DEFAULT 'draft'",
                "submitted_for_approval_at": "TIMESTAMP",
                "approved_by_id": "INTEGER",
                "approved_at": "TIMESTAMP",
                "rejected_by_id": "INTEGER",
                "rejected_at": "TIMESTAMP",
                "rejection_note": "TEXT NOT NULL DEFAULT ''",
                "official_verified_by_id": "INTEGER",
                "official_verified_at": "TIMESTAMP",
                "approved_revision_id": "INTEGER",
            }.items():
                if column_name not in course_columns:
                    connection.execute(text(f"ALTER TABLE courses ADD COLUMN {column_name} {ddl}"))
        if "course_chapters" in table_names:
            chapter_columns = {column["name"] for column in inspector.get_columns("course_chapters")}
            for column_name, ddl in {
                "description": "TEXT NOT NULL DEFAULT ''",
                "estimated_minutes": "INTEGER NOT NULL DEFAULT 0",
                "learning_objectives_json": "TEXT NOT NULL DEFAULT '[]'",
            }.items():
                if column_name not in chapter_columns:
                    connection.execute(text(f"ALTER TABLE course_chapters ADD COLUMN {column_name} {ddl}"))
        if "course_sections" in table_names:
            section_columns = {column["name"] for column in inspector.get_columns("course_sections")}
            for column_name, ddl in {
                "description": "TEXT NOT NULL DEFAULT ''",
                "estimated_minutes": "INTEGER NOT NULL DEFAULT 0",
            }.items():
                if column_name not in section_columns:
                    connection.execute(text(f"ALTER TABLE course_sections ADD COLUMN {column_name} {ddl}"))
        if "course_blocks" in table_names:
            block_columns = {column["name"] for column in inspector.get_columns("course_blocks")}
            for column_name, ddl in {
                "description": "TEXT NOT NULL DEFAULT ''",
                "estimated_minutes": "INTEGER NOT NULL DEFAULT 0",
                "alt_text": "TEXT NOT NULL DEFAULT ''",
                "transcript": "TEXT NOT NULL DEFAULT ''",
                "source_label": "VARCHAR(220) NOT NULL DEFAULT ''",
                "rubric_json": "TEXT NOT NULL DEFAULT '{}'",
                "completion_rule": "VARCHAR(40) NOT NULL DEFAULT 'manual'",
                "strict_media": "BOOLEAN NOT NULL DEFAULT FALSE",
            }.items():
                if column_name not in block_columns:
                    connection.execute(text(f"ALTER TABLE course_blocks ADD COLUMN {column_name} {ddl}"))
        if "course_progress" in table_names:
            progress_columns = {column["name"] for column in inspector.get_columns("course_progress")}
            for column_name, ddl in {
                "enrollment_source": "VARCHAR(40) NOT NULL DEFAULT 'self'",
                "assignment_id": "INTEGER",
                "deadline_at": "TIMESTAMP",
                "last_activity_at": "TIMESTAMP",
                "badge_awarded_at": "TIMESTAMP",
                "certificate_awarded_at": "TIMESTAMP",
            }.items():
                if column_name not in progress_columns:
                    connection.execute(text(f"ALTER TABLE course_progress ADD COLUMN {column_name} {ddl}"))
        if "course_block_progress" in table_names:
            block_progress_columns = {column["name"] for column in inspector.get_columns("course_block_progress")}
            if "response_text" not in block_progress_columns:
                connection.execute(text("ALTER TABLE course_block_progress ADD COLUMN response_text TEXT NOT NULL DEFAULT ''"))
        if "awards" in table_names:
            award_columns = {column["name"] for column in inspector.get_columns("awards")}
            if "course_id" not in award_columns:
                connection.execute(text("ALTER TABLE awards ADD COLUMN course_id INTEGER"))


def ensure_default_test_sections() -> None:
    with SessionLocal() as db:
        configs = db.scalars(select(TestConfig).order_by(TestConfig.id.asc())).all()
        changed = False
        for config in configs:
            sections = ordered_sections(config)
            if not sections:
                section = TestSection(
                    test_config_id=config.id,
                    title="Main Section",
                    position=1,
                    questions_per_attempt=int(config.questions_per_attempt or 0),
                    shuffle_questions=True,
                )
                db.add(section)
                db.flush()
                sections = [section]
                changed = True
            fallback_section = sections[0]
            for question in config.questions:
                if question.section_id is None:
                    question.section_id = fallback_section.id
                    changed = True
        if changed:
            db.commit()


def ensure_published_versions() -> None:
    with SessionLocal() as db:
        changed = False
        configs = db.scalars(select(TestConfig).order_by(TestConfig.id.asc())).all()
        for config in configs:
            if not config.status:
                config.status = TestConfigStatus.ACTIVE.value if config.is_active else TestConfigStatus.INACTIVE.value
                changed = True
            for question in config.questions:
                if question.current_version_id is None:
                    ensure_question_version(db, question)
                    changed = True
            if config.is_active and config.status == TestConfigStatus.ACTIVE.value and config.published_version_id is None and config.questions:
                publish_test_version(db, config)
                changed = True
        legacy_attempts = db.scalars(
            select(Attempt).where(Attempt.test_version_id.is_(None), Attempt.status != AttemptStatus.IN_PROGRESS.value)
        ).all()
        for attempt in legacy_attempts:
            attempt.legacy_summary_only = True
            changed = True
        if changed:
            db.commit()


def ensure_content_access_metadata() -> None:
    with SessionLocal() as db:
        changed = False
        for config in db.scalars(select(TestConfig).order_by(TestConfig.id.asc())).all():
            if not getattr(config, "content_origin", None):
                config.content_origin = ContentOrigin.OFFICIAL.value
                changed = True
            if config.status == TestConfigStatus.ACTIVE.value and config.published_version_id and config.approval_status != ContentApprovalStatus.PUBLISHED.value:
                config.approval_status = ContentApprovalStatus.PUBLISHED.value
                changed = True
            if config.created_by_id:
                creator = db.get(User, config.created_by_id)
                if creator is not None:
                    grant_many_permissions(db, creator, ASSESSMENT_CREATOR_PERMISSIONS, AccessScopeType.ASSESSMENT, config.id, granted_by_id=None)
                    changed = True
        for course in db.scalars(select(Course).order_by(Course.id.asc())).all():
            if not getattr(course, "content_origin", None):
                course.content_origin = ContentOrigin.OFFICIAL.value
                changed = True
            if course.status == CourseStatus.PUBLISHED.value and course.approval_status != ContentApprovalStatus.PUBLISHED.value:
                course.approval_status = ContentApprovalStatus.PUBLISHED.value
                changed = True
            if course.created_by_id:
                creator = db.get(User, course.created_by_id)
                if creator is not None:
                    grant_many_permissions(db, creator, COURSE_CREATOR_PERMISSIONS, AccessScopeType.COURSE, course.id, granted_by_id=None)
                    changed = True
        if changed:
            db.commit()


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_schema_columns()
    ensure_default_test_sections()
    ensure_published_versions()
    ensure_content_access_metadata()
    seed_system_access_grants()


@app.on_event("startup")
def on_startup():
    initialize_database()


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/auth/bootstrap-super-admin", response_model=UserOut)
def bootstrap_super_admin(payload: BootstrapSuperAdminIn, db: Annotated[Session, Depends(get_db)]):
    existing = db.scalar(select(User).where(User.role == UserRole.SUPER_ADMIN.value))
    if existing:
        raise HTTPException(status_code=409, detail="Super admin already exists.")

    same_username = db.scalar(select(User).where(User.username == payload.username.strip()))
    if same_username:
        raise HTTPException(status_code=409, detail="Username already exists.")

    same_email = db.scalar(select(User).where(User.email == payload.email))
    if same_email:
        raise HTTPException(status_code=409, detail="Email already exists.")

    user = User(
        username=payload.username.strip(),
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=UserRole.SUPER_ADMIN.value,
        credits=0,
    )
    db.add(user)
    db.flush()
    grant_many_permissions(db, user, ALL_PERMISSIONS, AccessScopeType.SITE, None, granted_by_id=None)
    db.commit()
    db.refresh(user)
    return serialize_user_with_access(db, user)


@app.post("/auth/login", response_model=TokenOut)
def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: Annotated[Session, Depends(get_db)]):
    login_value = form_data.username.strip()
    login_value_lower = login_value.lower()
    user = db.scalar(
        select(User).where(
            or_(
                func.lower(User.username) == login_value_lower,
                func.lower(User.email) == login_value_lower,
            )
        )
    )
    if user is None or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username/email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account is inactive.")
    token = create_access_token(user)
    return TokenOut(access_token=token)


@app.get("/auth/me", response_model=UserOut)
def auth_me(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    return serialize_user_with_access(db, current_user)


@app.get("/access/me", response_model=UserOut)
def access_me(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    return serialize_user_with_access(db, current_user)


@app.get("/access/grants", response_model=list[AccessGrantOut])
def list_access_grants(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    scope_type: AccessScopeType = Query(default=AccessScopeType.SITE),
    scope_id: int | None = Query(default=None),
):
    scope_value, clean_scope_id = normalize_access_scope(scope_type, scope_id)
    require_access(db, current_user, "access.manage", scope_value, clean_scope_id)
    query = select(AccessGrant).where(AccessGrant.scope_type == scope_value)
    query = query.where(AccessGrant.scope_id.is_(None) if clean_scope_id is None else AccessGrant.scope_id == clean_scope_id)
    grants = db.scalars(query.order_by(AccessGrant.user_id.asc(), AccessGrant.permission.asc())).all()
    return [serialize_access_grant(grant) for grant in grants if access_grant_is_active(grant)]


@app.get("/access/users", response_model=list[UserOut])
def list_access_eligible_users(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    scope_type: AccessScopeType = Query(default=AccessScopeType.SITE),
    scope_id: int | None = Query(default=None),
):
    scope_value, clean_scope_id = normalize_access_scope(scope_type, scope_id)
    require_access(db, current_user, "access.manage", scope_value, clean_scope_id)
    users = db.scalars(
        select(User)
        .where(User.is_active.is_(True), User.id != current_user.id)
        .order_by(func.lower(User.username).asc(), User.id.asc())
    ).all()
    return [serialize_user(user) for user in users]


@app.post("/access/grants", response_model=AccessGrantOut)
def create_access_grant(
    payload: AccessGrantCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    target = db.get(User, payload.user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.id == current_user.id:
        raise HTTPException(status_code=403, detail="Users cannot grant access to themselves. Request access instead.")
    permission = clean_permission(payload.permission)
    scope_value, clean_scope_id = normalize_access_scope(payload.scope_type, payload.scope_id)
    require_access(db, current_user, "access.manage", scope_value, clean_scope_id)
    require_access(db, current_user, permission, scope_value, clean_scope_id)
    grant = grant_access(
        db,
        target,
        permission,
        scope_value,
        clean_scope_id,
        granted_by_id=current_user.id,
        expires_at=payload.expires_at,
    )
    db.commit()
    db.refresh(grant)
    return serialize_access_grant(grant)


@app.delete("/access/grants/{grant_id}")
def delete_access_grant(
    grant_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    grant = db.get(AccessGrant, grant_id)
    if grant is None:
        raise HTTPException(status_code=404, detail="Access grant not found.")
    if grant.user_id == current_user.id:
        raise HTTPException(status_code=403, detail="Users cannot revoke or change their own access.")
    require_access(db, current_user, "access.manage", grant.scope_type, grant.scope_id)
    require_access(db, current_user, grant.permission, grant.scope_type, grant.scope_id)
    db.delete(grant)
    db.commit()
    return {"deleted": True}


@app.post("/access/requests", response_model=AccessRequestOut)
def create_access_request(
    payload: AccessRequestCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    target_user_id = payload.target_user_id or current_user.id
    target = db.get(User, target_user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found.")
    permissions = sorted({clean_permission(item) for item in payload.permissions})
    scope_value, clean_scope_id = normalize_access_scope(payload.scope_type, payload.scope_id)
    request = AccessRequest(
        requester_id=current_user.id,
        target_user_id=target.id,
        permissions_json=json.dumps(permissions),
        scope_type=scope_value,
        scope_id=clean_scope_id,
        reason=payload.reason.strip(),
        status=AccessRequestStatus.PENDING.value,
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return serialize_access_request(request)


@app.get("/access/requests", response_model=list[AccessRequestOut])
def list_access_requests(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    status_filter: AccessRequestStatus | None = Query(default=None, alias="status"),
):
    requests = db.scalars(select(AccessRequest).order_by(AccessRequest.created_at.desc(), AccessRequest.id.desc())).all()
    output = []
    for request in requests:
        if status_filter is not None and request.status != status_filter.value:
            continue
        if request.requester_id == current_user.id or request.target_user_id == current_user.id:
            output.append(request)
            continue
        if has_access(db, current_user, "access.request.review", request.scope_type, request.scope_id):
            output.append(request)
    return [serialize_access_request(item) for item in output]


@app.patch("/access/requests/{request_id}", response_model=AccessRequestOut)
def review_access_request(
    request_id: int,
    payload: AccessRequestReviewIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    request = db.get(AccessRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Access request not found.")
    if request.status != AccessRequestStatus.PENDING.value:
        raise HTTPException(status_code=409, detail="Access request has already been reviewed.")
    if request.target_user_id == current_user.id:
        raise HTTPException(status_code=403, detail="Users cannot approve access requests for themselves.")
    permissions = [clean_permission(item) for item in parse_json_list(request.permissions_json)]
    require_access(db, current_user, "access.request.review", request.scope_type, request.scope_id)
    if payload.approved:
        for permission in permissions:
            require_access(db, current_user, permission, request.scope_type, request.scope_id)
        target = db.get(User, request.target_user_id)
        if target is None:
            raise HTTPException(status_code=404, detail="Target user not found.")
        grant_many_permissions(db, target, set(permissions), request.scope_type, request.scope_id, granted_by_id=current_user.id)
        request.status = AccessRequestStatus.APPROVED.value
    else:
        request.status = AccessRequestStatus.REJECTED.value
    request.reviewed_by_id = current_user.id
    request.decision_note = payload.decision_note.strip()
    request.reviewed_at = dt.datetime.utcnow()
    db.commit()
    db.refresh(request)
    return serialize_access_request(request)


@app.get("/admin/users", response_model=list[UserOut])
def admin_list_users(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "user.view")
    users = db.scalars(select(User).order_by(User.id.asc())).all()
    return [serialize_user(user) for user in users]


@app.get("/admin/users/{user_id}/stats", response_model=UserAdminStatsOut)
def admin_user_stats(
    user_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "user.view")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if not can_manage_target_user(current_user, user):
        raise HTTPException(status_code=403, detail="You do not have permission to view this user.")
    return build_user_admin_stats(db, user)


@app.post("/admin/users", response_model=UserOut)
def admin_create_user(
    payload: UserCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "user.create")
    if payload.role != UserRole.USER:
        raise HTTPException(status_code=400, detail="Create users as standard accounts and grant access directly.")

    existing_username = db.scalar(select(User).where(User.username == payload.username.strip()))
    if existing_username:
        raise HTTPException(status_code=409, detail="Username already exists.")
    existing_email = db.scalar(select(User).where(User.email == payload.email))
    if existing_email:
        raise HTTPException(status_code=409, detail="Email already exists.")

    user = User(
        username=payload.username.strip(),
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=UserRole.USER.value,
        credits=payload.credits,
        created_by_id=current_user.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@app.patch("/admin/users/{user_id}", response_model=UserOut)
def admin_update_user(
    user_id: int,
    payload: UserAdminUpdateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "user.update_basic")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if not can_manage_target_user(current_user, user):
        raise HTTPException(status_code=403, detail="You do not have permission to modify this user.")

    if payload.role is not None and payload.role.value != user.role:
        raise HTTPException(status_code=400, detail="Roles are not editable. Grant access directly.")

    if payload.username is not None:
        username_clean = payload.username.strip()
        same_username = db.scalar(select(User).where(User.username == username_clean, User.id != user.id))
        if same_username:
            raise HTTPException(status_code=409, detail="Username already exists.")
        user.username = username_clean
    if payload.email is not None:
        same_email = db.scalar(select(User).where(User.email == payload.email, User.id != user.id))
        if same_email:
            raise HTTPException(status_code=409, detail="Email already exists.")
        user.email = payload.email
    if payload.credits is not None:
        user.credits = payload.credits
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.show_public_awards is not None:
        user.show_public_awards = payload.show_public_awards
    if payload.password is not None and payload.password.strip():
        user.password_hash = hash_password(payload.password)

    db.commit()
    db.refresh(user)
    return serialize_user(user)


@app.patch("/admin/users/{user_id}/credits", response_model=UserOut)
def admin_add_user_credits(
    user_id: int,
    payload: CreditUpdateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "user.update_basic")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if not can_manage_target_user(current_user, user):
        raise HTTPException(status_code=403, detail="You do not have permission to modify this user.")
    user.credits += payload.credits_to_add
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@app.delete("/admin/users/{user_id}")
def admin_delete_user(
    user_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "user.update_basic")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account.")
    if not can_manage_target_user(current_user, user):
        raise HTTPException(status_code=403, detail="You do not have permission to delete this user.")

    created_users = db.scalars(select(User).where(User.created_by_id == user.id)).all()
    for created_user in created_users:
        created_user.created_by_id = None

    db.execute(
        delete(UserFollow).where(
            (UserFollow.follower_id == user.id) | (UserFollow.following_id == user.id),
        )
    )
    db.execute(delete(TestComment).where(TestComment.user_id == user.id))
    db.execute(delete(Attempt).where(Attempt.user_id == user.id))
    db.delete(user)
    db.commit()
    return {"deleted": True}


@app.post("/admin/test-configs", response_model=TestConfigOut)
def admin_upsert_test_config(
    payload: TestConfigCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "assessment.create")
    badge_asset = sanitize_badge_svg_asset(payload.badge_asset)
    existing = db.scalar(
        select(TestConfig).where(
            TestConfig.topic_name == payload.topic_name.strip(),
            TestConfig.level_name == payload.level_name.strip(),
        )
    )
    if existing:
        require_assessment_permission(db, current_user, "assessment.edit", existing)
        existing.duration_seconds = payload.duration_seconds
        existing.passing_percent = payload.passing_percent
        existing.questions_per_attempt = payload.questions_per_attempt
        existing.shuffle_options = payload.shuffle_options
        existing.max_cheat_violations = payload.max_cheat_violations
        existing.status = payload.status.value
        existing.is_active = payload.status == TestConfigStatus.ACTIVE and payload.is_active
        existing.review_show_section_breakdown = payload.review_show_section_breakdown
        existing.review_show_wrong_answers = payload.review_show_wrong_answers
        existing.review_show_correct_answers = payload.review_show_correct_answers
        existing.review_show_open_answers = payload.review_show_open_answers
        existing.review_show_time_spent = payload.review_show_time_spent
        existing.certificate_enabled = payload.certificate_enabled
        existing.badge_enabled = payload.badge_enabled
        existing.badge_threshold_percent = payload.badge_threshold_percent
        existing.badge_asset = badge_asset
        existing.assessment_visibility = payload.assessment_visibility.value
        existing.updated_at = dt.datetime.utcnow()
        mark_assessment_changed_after_publication(existing)
        if not existing.sections:
            db.add(
                TestSection(
                    test_config_id=existing.id,
                    title="Main Section",
                    position=1,
                    questions_per_attempt=payload.questions_per_attempt,
                    shuffle_questions=True,
                )
            )
        db.commit()
        db.refresh(existing)
        return serialize_test_config(existing)

    config = TestConfig(
        topic_name=payload.topic_name.strip(),
        level_name=payload.level_name.strip(),
        duration_seconds=payload.duration_seconds,
        passing_percent=payload.passing_percent,
        questions_per_attempt=payload.questions_per_attempt,
        shuffle_options=payload.shuffle_options,
        max_cheat_violations=payload.max_cheat_violations,
        is_active=False,
        status=TestConfigStatus.DRAFT.value,
        created_by_id=current_user.id,
        content_origin=ContentOrigin.USER_CREATED.value,
        approval_status=ContentApprovalStatus.DRAFT.value,
        review_show_section_breakdown=payload.review_show_section_breakdown,
        review_show_wrong_answers=payload.review_show_wrong_answers,
        review_show_correct_answers=payload.review_show_correct_answers,
        review_show_open_answers=payload.review_show_open_answers,
        review_show_time_spent=payload.review_show_time_spent,
        certificate_enabled=payload.certificate_enabled,
        badge_enabled=payload.badge_enabled,
        badge_threshold_percent=payload.badge_threshold_percent,
        badge_asset=badge_asset,
        assessment_visibility=payload.assessment_visibility.value,
    )
    db.add(config)
    db.flush()
    grant_many_permissions(
        db,
        current_user,
        ASSESSMENT_CREATOR_PERMISSIONS,
        AccessScopeType.ASSESSMENT,
        config.id,
        granted_by_id=current_user.id,
    )
    db.add(
        TestSection(
            test_config_id=config.id,
            title="Main Section",
            position=1,
            questions_per_attempt=payload.questions_per_attempt,
            shuffle_questions=True,
        )
    )
    db.commit()
    db.refresh(config)
    return serialize_test_config(config)


@app.get("/admin/test-configs", response_model=list[TestConfigOut])
def admin_list_test_configs(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    configs = db.scalars(select(TestConfig).order_by(TestConfig.topic_name, TestConfig.level_name)).all()
    return [serialize_test_config(config) for config in configs if user_can_view_admin_assessment(db, current_user, config)]


@app.patch("/admin/test-configs/{test_config_id}", response_model=TestConfigOut)
def admin_update_test_config(
    test_config_id: int,
    payload: TestConfigUpdateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    config = require_assessment_permission(db, current_user, "assessment.edit", test_config_id)

    if payload.topic_name is not None:
        config.topic_name = payload.topic_name.strip()
    if payload.level_name is not None:
        config.level_name = payload.level_name.strip()
    if payload.duration_seconds is not None:
        config.duration_seconds = payload.duration_seconds
    if payload.passing_percent is not None:
        config.passing_percent = payload.passing_percent
    if payload.questions_per_attempt is not None:
        config.questions_per_attempt = payload.questions_per_attempt
    if payload.shuffle_options is not None:
        config.shuffle_options = payload.shuffle_options
    if payload.max_cheat_violations is not None:
        config.max_cheat_violations = payload.max_cheat_violations
    if payload.is_active is not None:
        config.is_active = payload.is_active and config.status == TestConfigStatus.ACTIVE.value
    if payload.status is not None:
        if (
            payload.status == TestConfigStatus.ACTIVE
            and config.status != TestConfigStatus.ACTIVE.value
            and not has_access(db, current_user, "assessment.publish", AccessScopeType.ASSESSMENT, config.id)
        ):
            raise HTTPException(status_code=403, detail="Publishing this assessment requires publish access.")
        config.status = payload.status.value
        config.is_active = payload.status == TestConfigStatus.ACTIVE and config.published_version_id is not None
    if payload.review_show_section_breakdown is not None:
        config.review_show_section_breakdown = payload.review_show_section_breakdown
    if payload.review_show_wrong_answers is not None:
        config.review_show_wrong_answers = payload.review_show_wrong_answers
    if payload.review_show_correct_answers is not None:
        config.review_show_correct_answers = payload.review_show_correct_answers
    if payload.review_show_open_answers is not None:
        config.review_show_open_answers = payload.review_show_open_answers
    if payload.review_show_time_spent is not None:
        config.review_show_time_spent = payload.review_show_time_spent
    if payload.certificate_enabled is not None:
        config.certificate_enabled = payload.certificate_enabled
    if payload.badge_enabled is not None:
        config.badge_enabled = payload.badge_enabled
    if payload.badge_threshold_percent is not None:
        config.badge_threshold_percent = payload.badge_threshold_percent
    if "badge_asset" in payload.model_fields_set:
        config.badge_asset = sanitize_badge_svg_asset(payload.badge_asset)
    if payload.assessment_visibility is not None:
        config.assessment_visibility = payload.assessment_visibility.value
    config.updated_at = dt.datetime.utcnow()
    mark_assessment_changed_after_publication(config)

    db.commit()
    db.refresh(config)
    return serialize_test_config(config)


@app.post("/admin/test-configs/{test_config_id}/publish", response_model=PublishTestOut)
def admin_publish_test_config(
    test_config_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    config = require_assessment_permission(db, current_user, "assessment.publish", test_config_id)
    version = publish_test_version(db, config)
    config.status = TestConfigStatus.ACTIVE.value
    config.is_active = True
    config.assessment_visibility = AssessmentVisibility.PUBLIC.value
    config.approval_status = ContentApprovalStatus.PUBLISHED.value
    config.approved_by_id = current_user.id
    config.approved_at = dt.datetime.utcnow()
    config.rejected_by_id = None
    config.rejected_at = None
    config.rejection_note = ""
    db.commit()
    db.refresh(config)
    return PublishTestOut(
        test_config=serialize_test_config(config),
        version_id=version.id,
        version_number=version.version_number,
    )


@app.post("/admin/test-configs/{test_config_id}/submit-approval", response_model=TestConfigOut)
def admin_submit_test_config_approval(
    test_config_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    config = require_assessment_permission(db, current_user, "assessment.submit_for_approval", test_config_id)
    if not config.questions:
        raise HTTPException(status_code=400, detail="Cannot submit an assessment without questions.")
    config.approval_status = ContentApprovalStatus.PENDING_APPROVAL.value
    config.submitted_for_approval_at = dt.datetime.utcnow()
    config.rejected_by_id = None
    config.rejected_at = None
    config.rejection_note = ""
    db.commit()
    db.refresh(config)
    return serialize_test_config(config)


@app.post("/admin/test-configs/{test_config_id}/approval", response_model=PublishTestOut)
def admin_review_test_config_approval(
    test_config_id: int,
    payload: ApprovalDecisionIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    config = require_assessment_permission(db, current_user, "assessment.approve_publish", test_config_id)
    if config.created_by_id == current_user.id and not has_access(db, current_user, "assessment.publish", AccessScopeType.ASSESSMENT, config.id):
        raise HTTPException(status_code=403, detail="Creators cannot approve their own assessment without publish access.")
    if not payload.approved:
        config.approval_status = ContentApprovalStatus.REJECTED.value
        config.rejected_by_id = current_user.id
        config.rejected_at = dt.datetime.utcnow()
        config.rejection_note = payload.decision_note.strip()
        db.commit()
        db.refresh(config)
        return PublishTestOut(test_config=serialize_test_config(config), version_id=0, version_number=0)
    version = publish_test_version(db, config)
    config.status = TestConfigStatus.ACTIVE.value
    config.is_active = True
    config.assessment_visibility = AssessmentVisibility.PUBLIC.value
    config.approval_status = ContentApprovalStatus.PUBLISHED.value
    config.approved_by_id = current_user.id
    config.approved_at = dt.datetime.utcnow()
    config.rejected_by_id = None
    config.rejected_at = None
    config.rejection_note = ""
    db.commit()
    db.refresh(config)
    return PublishTestOut(test_config=serialize_test_config(config), version_id=version.id, version_number=version.version_number)


@app.post("/admin/test-configs/{test_config_id}/official", response_model=TestConfigOut)
def admin_mark_test_config_official(
    test_config_id: int,
    payload: OfficialContentIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    config = db.get(TestConfig, test_config_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Test config not found.")
    require_access(db, current_user, "content.mark_official", AccessScopeType.ASSESSMENT, config.id)
    if payload.official:
        config.content_origin = ContentOrigin.OFFICIAL.value
        config.official_verified_by_id = current_user.id
        config.official_verified_at = dt.datetime.utcnow()
    else:
        config.content_origin = ContentOrigin.USER_CREATED.value
        config.official_verified_by_id = None
        config.official_verified_at = None
    db.commit()
    db.refresh(config)
    return serialize_test_config(config)


@app.delete("/admin/test-configs/{test_config_id}")
def admin_delete_test_config(
    test_config_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    config = require_assessment_permission(db, current_user, "assessment.delete", test_config_id)

    attempt_count = db.scalar(select(func.count(Attempt.id)).where(Attempt.test_config_id == test_config_id)) or 0
    if int(attempt_count) > 0:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete a test config that already has attempts.",
        )

    db.execute(delete(TestComment).where(TestComment.test_config_id == test_config_id))
    db.delete(config)
    db.commit()
    return {"deleted": True}


@app.get("/admin/test-sections", response_model=list[TestSectionOut])
def admin_list_test_sections(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    test_config_id: int | None = Query(default=None),
):
    if test_config_id is not None:
        require_assessment_permission(db, current_user, "assessment.view_admin", test_config_id)
    query = select(TestSection).order_by(TestSection.test_config_id.asc(), TestSection.position.asc(), TestSection.id.asc())
    if test_config_id is not None:
        query = query.where(TestSection.test_config_id == test_config_id)
    sections = db.scalars(query).all()
    return [
        serialize_test_section(section)
        for section in sections
        if user_can_view_admin_assessment(db, current_user, section.test_config)
    ]


@app.post("/admin/test-configs/{test_config_id}/sections", response_model=TestSectionOut)
def admin_create_test_section(
    test_config_id: int,
    payload: TestSectionCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    config = require_assessment_permission(db, current_user, "assessment.edit", test_config_id)
    next_position = (db.scalar(select(func.max(TestSection.position)).where(TestSection.test_config_id == test_config_id)) or 0) + 1
    section = TestSection(
        test_config_id=test_config_id,
        title=payload.title.strip(),
        position=payload.position or next_position,
        questions_per_attempt=payload.questions_per_attempt,
        shuffle_questions=payload.shuffle_questions,
    )
    db.add(section)
    mark_assessment_changed_after_publication(config)
    db.commit()
    db.refresh(section)
    return serialize_test_section(section)


@app.patch("/admin/test-sections/{section_id}", response_model=TestSectionOut)
def admin_update_test_section(
    section_id: int,
    payload: TestSectionUpdateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    section = db.get(TestSection, section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found.")
    require_assessment_permission(db, current_user, "assessment.edit", section.test_config)
    if payload.title is not None:
        section.title = payload.title.strip()
    if payload.position is not None:
        section.position = payload.position
    if payload.questions_per_attempt is not None:
        section.questions_per_attempt = payload.questions_per_attempt
    if payload.shuffle_questions is not None:
        section.shuffle_questions = payload.shuffle_questions
    mark_assessment_changed_after_publication(section.test_config)
    db.commit()
    db.refresh(section)
    return serialize_test_section(section)


@app.delete("/admin/test-sections/{section_id}")
def admin_delete_test_section(
    section_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    section = db.get(TestSection, section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found.")
    require_assessment_permission(db, current_user, "assessment.edit", section.test_config)
    sibling = db.scalar(
        select(TestSection)
        .where(TestSection.test_config_id == section.test_config_id, TestSection.id != section.id)
        .order_by(TestSection.position.asc(), TestSection.id.asc())
    )
    if sibling is None:
        raise HTTPException(status_code=409, detail="A test must keep at least one section.")
    questions = db.scalars(select(Question).where(Question.section_id == section.id)).all()
    for question in questions:
        question.section_id = sibling.id
    mark_assessment_changed_after_publication(section.test_config)
    db.delete(section)
    db.commit()
    return {"deleted": True, "moved_to_section_id": sibling.id}


@app.post("/admin/questions", response_model=QuestionPublicOut)
def admin_add_question(
    payload: QuestionCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    config = require_assessment_permission(db, current_user, "assessment.edit", payload.test_config_id)
    section = db.get(TestSection, payload.section_id) if payload.section_id else None
    if section is None:
        section = ordered_sections(config)[0] if config.sections else None
    if section is None:
        section = TestSection(test_config_id=config.id, title="Main Section", position=1)
        db.add(section)
        db.flush()
    if section.test_config_id != config.id:
        raise HTTPException(status_code=400, detail="Section does not belong to this test.")
    question_type = payload.question_type
    cleaned_options, clean_correct_indices, clean_accepted_answers = validate_question_definition(
        question_type,
        payload.options,
        payload.correct_indices,
        payload.accepted_answers,
    )

    question = Question(
        test_config_id=payload.test_config_id,
        section_id=section.id,
        question_text=payload.question_text.strip(),
        options_json=build_question_payload(cleaned_options, clean_correct_indices, clean_accepted_answers),
        correct_index=clean_correct_indices[0] if clean_correct_indices else 0,
        question_type=question_type.value,
        points=payload.points,
    )
    db.add(question)
    db.flush()
    create_question_version(db, question)
    config.updated_at = dt.datetime.utcnow()
    mark_assessment_changed_after_publication(config)
    db.commit()
    db.refresh(question)
    return QuestionPublicOut(
        id=question.id,
        section_id=question.section_id,
        section_title=section.title,
        question_text=question.question_text,
        question_type=question_type,
        points=question.points,
        options=cleaned_options,
    )


@app.get("/admin/questions", response_model=list[QuestionAdminOut])
def admin_list_questions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    test_config_id: int | None = Query(default=None),
):
    if test_config_id is not None:
        require_assessment_permission(db, current_user, "assessment.view_admin", test_config_id)
    query = select(Question).order_by(Question.id.desc())
    if test_config_id is not None:
        query = query.where(Question.test_config_id == test_config_id)
    questions = db.scalars(query).all()
    return [
        serialize_question_admin(item)
        for item in questions
        if user_can_view_admin_assessment(db, current_user, item.test_config)
    ]


@app.patch("/admin/questions/{question_id}", response_model=QuestionAdminOut)
def admin_update_question(
    question_id: int,
    payload: QuestionUpdateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    question = db.get(Question, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found.")
    require_assessment_permission(db, current_user, "assessment.edit", question.test_config)

    if payload.section_id is not None:
        section = db.get(TestSection, payload.section_id)
        if section is None or section.test_config_id != question.test_config_id:
            raise HTTPException(status_code=400, detail="Section does not belong to this test.")
        question.section_id = section.id

    if payload.question_text is not None:
        question.question_text = payload.question_text.strip()

    current_type = parse_question_type(question.question_type)
    question_type = payload.question_type or current_type
    options, correct_indices, accepted_answers = parse_question_details(question.options_json, question.correct_index)
    if payload.options is not None:
        options = payload.options
        correct_indices = [item for item in correct_indices if item < len(options)]

    if payload.correct_indices is not None:
        correct_indices = payload.correct_indices
    if payload.accepted_answers is not None:
        accepted_answers = payload.accepted_answers
    if payload.points is not None:
        question.points = payload.points

    options, correct_indices, accepted_answers = validate_question_definition(
        question_type,
        options,
        correct_indices,
        accepted_answers,
    )
    question.question_type = question_type.value
    question.correct_index = correct_indices[0] if correct_indices else 0
    question.options_json = build_question_payload(options, correct_indices, accepted_answers)
    create_question_version(db, question)
    question.test_config.updated_at = dt.datetime.utcnow()
    mark_assessment_changed_after_publication(question.test_config)

    db.commit()
    db.refresh(question)
    return serialize_question_admin(question)


@app.patch("/admin/questions/batch", response_model=list[QuestionAdminOut])
def admin_batch_update_questions(
    payload: QuestionBatchUpdateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    question_ids = sorted({int(item) for item in payload.question_ids})
    questions = db.scalars(select(Question).where(Question.id.in_(question_ids))).all()
    if len(questions) != len(question_ids):
        raise HTTPException(status_code=404, detail="One or more questions were not found.")
    for question in questions:
        require_assessment_permission(db, current_user, "assessment.edit", question.test_config)

    section = None
    if payload.section_id is not None:
        section = db.get(TestSection, payload.section_id)
        if section is None:
            raise HTTPException(status_code=404, detail="Section not found.")
        test_ids = {question.test_config_id for question in questions}
        if test_ids != {section.test_config_id}:
            raise HTTPException(status_code=400, detail="Selected questions must belong to the target test.")

    for question in questions:
        if section is not None:
            question.section_id = section.id
        if payload.points is not None:
            question.points = payload.points
        create_question_version(db, question)
        mark_assessment_changed_after_publication(question.test_config)
    db.commit()
    for question in questions:
        db.refresh(question)
    return [serialize_question_admin(question) for question in questions]


@app.post("/admin/questions/batch-delete")
def admin_batch_delete_questions(
    payload: QuestionBatchDeleteIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    question_ids = sorted({int(item) for item in payload.question_ids})
    questions = db.scalars(select(Question).where(Question.id.in_(question_ids))).all()
    if len(questions) != len(question_ids):
        raise HTTPException(status_code=404, detail="One or more questions were not found.")
    for question in questions:
        require_assessment_permission(db, current_user, "assessment.edit", question.test_config)
        mark_assessment_changed_after_publication(question.test_config)
        db.delete(question)
    db.commit()
    return {"deleted": len(questions)}


@app.delete("/admin/questions/{question_id}")
def admin_delete_question(
    question_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    question = db.get(Question, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found.")
    require_assessment_permission(db, current_user, "assessment.edit", question.test_config)
    mark_assessment_changed_after_publication(question.test_config)
    db.delete(question)
    db.commit()
    return {"deleted": True}


@app.get("/admin/question-analytics", response_model=list[QuestionAnalyticsOut])
def admin_question_analytics(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    test_config_id: int | None = Query(default=None),
    section_title: str | None = Query(default=None),
    question_id: int | None = Query(default=None),
    test_version_id: int | None = Query(default=None),
):
    if test_config_id is not None:
        require_assessment_permission(db, current_user, "assessment.view_results", test_config_id)
    else:
        require_access(db, current_user, "report.view")
    query = (
        select(AttemptAnswer, Attempt)
        .join(Attempt, AttemptAnswer.attempt_id == Attempt.id)
        .where(Attempt.status != AttemptStatus.IN_PROGRESS.value)
    )
    if test_config_id is not None:
        query = query.where(Attempt.test_config_id == test_config_id)
    if question_id is not None:
        query = query.where(AttemptAnswer.question_id == question_id)
    if test_version_id is not None:
        query = query.where(Attempt.test_version_id == test_version_id)
    if section_title:
        query = query.where(func.lower(AttemptAnswer.section_title) == section_title.strip().lower())
    rows = db.execute(query).all()
    grouped: dict[tuple[int | None, int | None], dict] = {}
    for answer, attempt in rows:
        key = (answer.question_id, answer.question_version_id)
        item = grouped.setdefault(
            key,
            {
                "question_id": answer.question_id,
                "question_version_id": answer.question_version_id,
                "test_config_id": attempt.test_config_id,
                "test_version_id": attempt.test_version_id,
                "section_title": answer.section_title,
                "question_text": answer.question_text,
                "question_type": parse_question_type(answer.question_type),
                "attempts": 0,
                "correct": 0,
                "score": 0,
                "max_score": max(int(answer.max_points or 1), 1),
                "wrong_choices": {},
            },
        )
        item["attempts"] += 1
        item["correct"] += 1 if answer.is_correct else 0
        item["score"] += int(answer.awarded_points or 0)
        item["max_score"] = max(item["max_score"], max(int(answer.max_points or 1), 1))
        if not answer.is_correct:
            selected = parse_answer_json(answer.selected_answer_json)
            text_value = selected.get("text")
            if isinstance(text_value, list):
                label = ", ".join(str(item) for item in text_value if str(item).strip())
            else:
                label = str(text_value or answer.open_answer_text or "").strip()
            if label:
                item["wrong_choices"][label] = item["wrong_choices"].get(label, 0) + 1

    output = []
    for item in grouped.values():
        attempts = max(int(item["attempts"]), 1)
        wrong_choices = item["wrong_choices"]
        most_wrong = max(wrong_choices.items(), key=lambda pair: pair[1])[0] if wrong_choices else None
        output.append(
            QuestionAnalyticsOut(
                question_id=item["question_id"],
                question_version_id=item["question_version_id"],
                test_config_id=item["test_config_id"],
                test_version_id=item["test_version_id"],
                section_title=item["section_title"],
                question_text=item["question_text"],
                question_type=item["question_type"],
                attempts=item["attempts"],
                correct_percent=round((item["correct"] / attempts) * 100, 2),
                average_score=round(item["score"] / attempts, 2),
                max_score=item["max_score"],
                most_chosen_wrong_answer=most_wrong,
            )
        )
    output.sort(key=lambda item: (-item.attempts, item.section_title.lower(), item.question_text.lower()))
    return output


CSV_IMPORT_COLUMNS = [
    "section_title",
    "question_type",
    "points",
    "question_text",
    "options",
    "correct_indices",
    "accepted_answers",
]


@app.get("/admin/questions/import-template")
def admin_question_import_template(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "assessment.create")
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_IMPORT_COLUMNS)
    writer.writeheader()
    writer.writerow(
        {
            "section_title": "Route Readiness",
            "question_type": "one_answer",
            "points": "1",
            "question_text": "What should be confirmed before departure?",
            "options": "Stops|timing|vehicle assignment|all of the above",
            "correct_indices": "3",
            "accepted_answers": "",
        }
    )
    writer.writerow(
        {
            "section_title": "Route Readiness",
            "question_type": "open_question",
            "points": "2",
            "question_text": "Name one route detail that should be checked.",
            "options": "",
            "correct_indices": "",
            "accepted_answers": "stops|delivery windows|route constraints",
        }
    )
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="question_import_template.csv"'},
    )


@app.get("/admin/questions/export")
def admin_export_questions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    test_config_id: int,
):
    require_assessment_permission(db, current_user, "assessment.view_admin", test_config_id)
    questions = db.scalars(
        select(Question).where(Question.test_config_id == test_config_id).order_by(Question.section_id.asc(), Question.id.asc())
    ).all()
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_IMPORT_COLUMNS)
    writer.writeheader()
    for question in questions:
        options, correct_indices, accepted_answers = parse_question_details(question.options_json, question.correct_index)
        writer.writerow(
            {
                "section_title": question.section.title if question.section else "Main Section",
                "question_type": question.question_type,
                "points": str(max(int(question.points or 1), 1)),
                "question_text": question.question_text,
                "options": "|".join(options),
                "correct_indices": ",".join(str(item) for item in correct_indices),
                "accepted_answers": "|".join(accepted_answers),
            }
        )
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="test_{test_config_id}_questions.csv"'},
    )


@app.post("/admin/questions/import")
async def admin_import_questions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    test_config_id: int,
    file: UploadFile = File(...),
    dry_run: bool = Query(default=False),
):
    config = require_assessment_permission(db, current_user, "assessment.edit", test_config_id)
    raw = await file.read()
    try:
        text_value = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded.") from error
    reader = csv.DictReader(io.StringIO(text_value))
    missing = [column for column in CSV_IMPORT_COLUMNS if column not in (reader.fieldnames or [])]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing columns: {', '.join(missing)}")
    errors = []
    created = 0
    section_cache = {section.title.strip().lower(): section for section in config.sections}
    for row_number, row in enumerate(reader, start=2):
        try:
            section_title = (row.get("section_title") or "Main Section").strip() or "Main Section"
            section = section_cache.get(section_title.lower())
            if section is None:
                section = TestSection(
                    test_config_id=config.id,
                    title=section_title,
                    position=(db.scalar(select(func.max(TestSection.position)).where(TestSection.test_config_id == config.id)) or 0) + 1,
                    questions_per_attempt=0,
                    shuffle_questions=True,
                )
                if not dry_run:
                    db.add(section)
                    db.flush()
                section_cache[section_title.lower()] = section
            question_type = parse_question_type(row.get("question_type"))
            options = [item.strip() for item in (row.get("options") or "").split("|") if item.strip()]
            correct_indices = [
                int(item.strip())
                for item in (row.get("correct_indices") or "").split(",")
                if item.strip()
            ]
            accepted_answers = [item.strip() for item in (row.get("accepted_answers") or "").split("|") if item.strip()]
            points = max(int(row.get("points") or 1), 1)
            question_text = (row.get("question_text") or "").strip()
            if not question_text:
                raise ValueError("Question text is required.")
            options, correct_indices, accepted_answers = validate_question_definition(
                question_type,
                options,
                correct_indices,
                accepted_answers,
            )
            if not dry_run:
                question = Question(
                    test_config_id=config.id,
                    section_id=section.id,
                    question_text=question_text,
                    options_json=build_question_payload(options, correct_indices, accepted_answers),
                    correct_index=correct_indices[0] if correct_indices else 0,
                    question_type=question_type.value,
                    points=points,
                )
                db.add(question)
                db.flush()
                create_question_version(db, question)
            created += 1
        except Exception as error:
            errors.append({"row": row_number, "error": str(error)})
    if errors:
        db.rollback()
        return {"imported": 0, "dry_run": dry_run, "errors": errors}
    if not dry_run:
        config.updated_at = dt.datetime.utcnow()
        mark_assessment_changed_after_publication(config)
        db.commit()
    return {"imported": created, "dry_run": dry_run, "errors": []}


def serialize_group(db: Session, group: Group) -> GroupOut:
    user_ids = db.scalars(select(GroupMembership.user_id).where(GroupMembership.group_id == group.id)).all()
    ids = [int(item) for item in user_ids]
    return GroupOut(
        id=group.id,
        name=group.name,
        description=group.description or "",
        user_ids=ids,
        member_count=len(ids),
    )


@app.get("/admin/groups", response_model=list[GroupOut])
def admin_list_groups(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "user.view")
    groups = db.scalars(select(Group).order_by(Group.name.asc())).all()
    return [serialize_group(db, group) for group in groups]


@app.post("/admin/groups", response_model=GroupOut)
def admin_save_group(
    payload: GroupIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "user.update_basic")
    name = payload.name.strip()
    existing = db.scalar(select(Group).where(func.lower(Group.name) == name.lower()))
    group = existing or Group(name=name, description=payload.description.strip())
    group.description = payload.description.strip()
    db.add(group)
    db.flush()
    db.execute(delete(GroupMembership).where(GroupMembership.group_id == group.id))
    for user_id in sorted({int(item) for item in payload.user_ids}):
        if db.get(User, user_id) is not None:
            db.add(GroupMembership(group_id=group.id, user_id=user_id))
    db.commit()
    db.refresh(group)
    return serialize_group(db, group)


@app.post("/admin/assets/upload-url", response_model=AssetUploadUrlOut)
def admin_asset_upload_url(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    filename: str | None = Query(default=None, max_length=180),
    content_type: str | None = Query(default=None, max_length=160),
    size_bytes: int | None = Query(default=None, ge=1, le=LEARNING_ASSET_MAX_BYTES),
):
    require_access(db, current_user, "asset.upload")
    if minio_env_configured() and filename and content_type and size_bytes:
        asset, upload_url = create_minio_presigned_asset(
            db,
            filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            owner_user_id=current_user.id,
        )
        db.commit()
        db.refresh(asset)
        return AssetUploadUrlOut(
            upload_url=upload_url,
            method="PUT",
            form_field="",
            storage_backend="minio",
            bucket=LEARNING_ASSET_BUCKET,
            asset=serialize_asset(asset),
            object_key=asset.object_key,
            headers={"Content-Type": asset.content_type},
        )
    return AssetUploadUrlOut(
        upload_url="/admin/assets/upload",
        storage_backend="minio" if minio_env_configured() else "local",
        bucket=LEARNING_ASSET_BUCKET,
    )


@app.post("/admin/assets/upload", response_model=AssetOut)
async def admin_upload_asset(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
):
    require_access(db, current_user, "asset.upload")
    content = await file.read()
    asset = save_learning_asset(
        db,
        content=content,
        filename=file.filename or "learning-asset",
        content_type=file.content_type or "application/octet-stream",
        owner_user_id=current_user.id,
    )
    db.commit()
    db.refresh(asset)
    return serialize_asset(asset)


@app.get("/admin/courses", response_model=list[CourseOut])
def admin_list_courses(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    courses = db.scalars(select(Course).order_by(Course.updated_at.desc(), Course.id.desc())).all()
    return [serialize_course(db, course, include_structure=True) for course in courses if user_can_view_admin_course(db, current_user, course)]


@app.post("/admin/courses/authoring-suggestions", response_model=CourseAuthoringSuggestionOut)
def admin_course_authoring_suggestions(
    payload: CourseAuthoringSuggestionIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "course.create")
    title = payload.title.strip() or "New Course"
    goal = payload.goal.strip() or "help learners build practical understanding and demonstrate readiness"
    skills = clean_text_list(payload.skills, max_items=8) or ["Core concepts", "Practice", "Assessment readiness"]
    minutes = max(int(payload.duration_minutes or 120), 15)
    module_count = 4 if minutes >= 180 else 3
    minutes_per_module = max(minutes // module_count, 10)
    modules = []
    for index in range(module_count):
        skill = skills[index % len(skills)]
        modules.append(
            {
                "title": f"Module {index + 1}: {skill}",
                "description": f"Learners connect {skill.lower()} to {goal}.",
                "estimated_minutes": minutes_per_module,
                "learning_objectives": [
                    f"Explain the role of {skill.lower()}",
                    f"Apply {skill.lower()} in a realistic scenario",
                ],
                "items": [
                    {"type": "lesson", "title": f"{skill} overview", "description": "Introduce the main ideas and expected outcome.", "estimated_minutes": max(minutes_per_module // 3, 5)},
                    {"type": "video", "title": f"{skill} walkthrough", "description": "Show the process or example learners should follow.", "estimated_minutes": max(minutes_per_module // 3, 5)},
                    {"type": "assessment", "title": f"{skill} check", "description": "Verify that learners can apply this module before moving on.", "estimated_minutes": max(minutes_per_module // 4, 5)},
                ],
            }
        )
    return CourseAuthoringSuggestionOut(
        provider="manual_template",
        course={
            "title": title,
            "subtitle": f"A structured course for {payload.audience.strip() or 'learners'}",
            "summary": f"This course is designed to {goal}.",
            "level": payload.level.strip() or "Beginner",
            "estimated_minutes": minutes,
            "skills": skills,
            "learning_objectives": [
                f"Understand the foundations of {title}",
                "Practice with guided learning items",
                "Demonstrate readiness through checks or assessments",
            ],
        },
        modules=modules,
        assessments=[
            {
                "title": f"{title} final check",
                "description": "A final assessment that confirms course-level readiness.",
                "question_guidance": "Use scenario-based one-answer and multiple-choice questions.",
            }
        ],
    )


@app.post("/admin/courses", response_model=CourseOut)
def admin_create_course(
    payload: CourseCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    require_access(db, current_user, "course.create")
    title = payload.title.strip()
    course = Course(
        title=title,
        slug=unique_course_slug(db, title),
        subtitle=payload.subtitle.strip(),
        summary=payload.summary.strip(),
        level=payload.level.strip(),
        language=payload.language.strip() or "English",
        instructor_name=payload.instructor_name.strip(),
        estimated_minutes=payload.estimated_minutes,
        skills_json=json.dumps(clean_text_list(payload.skills)),
        learning_objectives_json=json.dumps(clean_text_list(payload.learning_objectives, max_len=220)),
        visibility=CourseVisibility.PRIVATE.value,
        created_by_id=current_user.id,
        content_origin=ContentOrigin.USER_CREATED.value,
        approval_status=ContentApprovalStatus.DRAFT.value,
        cover_url=validate_web_or_relative_url(payload.cover_url),
        xp_reward=payload.xp_reward,
        completion_badge_enabled=payload.completion_badge_enabled,
        certificate_enabled=payload.certificate_enabled,
        badge_enabled=payload.badge_enabled,
        strict_media=payload.strict_media,
        max_media_violations=payload.max_media_violations,
    )
    db.add(course)
    db.flush()
    grant_many_permissions(
        db,
        current_user,
        COURSE_CREATOR_PERMISSIONS,
        AccessScopeType.COURSE,
        course.id,
        granted_by_id=current_user.id,
    )
    chapter = CourseChapter(course_id=course.id, title="Introduction", position=1)
    db.add(chapter)
    db.flush()
    db.add(CourseSection(chapter_id=chapter.id, title="Start Here", position=1))
    db.commit()
    db.refresh(course)
    return serialize_course(db, course, include_structure=True)


@app.get("/admin/courses/{course_id}", response_model=CourseOut)
def admin_get_course(
    course_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.view_admin", course_id)
    return serialize_course(db, course, include_structure=True)


@app.patch("/admin/courses/{course_id}", response_model=CourseOut)
def admin_update_course(
    course_id: int,
    payload: CourseUpdateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.edit", course_id)
    if payload.title is not None:
        course.title = payload.title.strip()
        course.slug = unique_course_slug(db, course.title, existing_id=course.id)
    if payload.subtitle is not None:
        course.subtitle = payload.subtitle.strip()
    if payload.summary is not None:
        course.summary = payload.summary.strip()
    if payload.level is not None:
        course.level = payload.level.strip()
    if payload.language is not None:
        course.language = payload.language.strip() or "English"
    if payload.instructor_name is not None:
        course.instructor_name = payload.instructor_name.strip()
    if payload.estimated_minutes is not None:
        course.estimated_minutes = payload.estimated_minutes
    if payload.skills is not None:
        course.skills_json = json.dumps(clean_text_list(payload.skills))
    if payload.learning_objectives is not None:
        course.learning_objectives_json = json.dumps(clean_text_list(payload.learning_objectives, max_len=220))
    if payload.visibility is not None:
        if (
            payload.visibility == CourseVisibility.PUBLIC
            and course.visibility != CourseVisibility.PUBLIC.value
            and not has_access(db, current_user, "course.publish", AccessScopeType.COURSE, course.id)
        ):
            raise HTTPException(status_code=403, detail="Public visibility requires publish access or approval.")
        course.visibility = payload.visibility.value
    if payload.status is not None:
        if (
            payload.status == CourseStatus.PUBLISHED
            and course.status != CourseStatus.PUBLISHED.value
            and not has_access(db, current_user, "course.publish", AccessScopeType.COURSE, course.id)
        ):
            raise HTTPException(status_code=403, detail="Publishing this course requires publish access.")
        course.status = payload.status.value
        if payload.status == CourseStatus.PUBLISHED and course.published_at is None:
            course.published_at = dt.datetime.utcnow()
    if "cover_url" in payload.model_fields_set:
        course.cover_url = validate_web_or_relative_url(payload.cover_url)
    if payload.xp_reward is not None:
        course.xp_reward = payload.xp_reward
    if payload.completion_badge_enabled is not None:
        course.completion_badge_enabled = payload.completion_badge_enabled
    if payload.certificate_enabled is not None:
        course.certificate_enabled = payload.certificate_enabled
    if payload.badge_enabled is not None:
        course.badge_enabled = payload.badge_enabled
    if payload.strict_media is not None:
        course.strict_media = payload.strict_media
    if payload.max_media_violations is not None:
        course.max_media_violations = payload.max_media_violations
    course.updated_at = dt.datetime.utcnow()
    mark_course_changed_after_publication(course)
    db.commit()
    db.refresh(course)
    return serialize_course(db, course, include_structure=True)


@app.post("/admin/courses/{course_id}/publish", response_model=CourseOut)
def admin_publish_course(
    course_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.publish", course_id)
    if not course_ordered_blocks(course):
        raise HTTPException(status_code=400, detail="Cannot publish a course without content blocks.")
    course.status = CourseStatus.PUBLISHED.value
    course.visibility = CourseVisibility.PUBLIC.value
    course.approval_status = ContentApprovalStatus.PUBLISHED.value
    course.approved_by_id = current_user.id
    course.approved_at = dt.datetime.utcnow()
    course.rejected_by_id = None
    course.rejected_at = None
    course.rejection_note = ""
    course.published_at = dt.datetime.utcnow()
    course.updated_at = dt.datetime.utcnow()
    create_approved_course_revision(db, course, current_user)
    db.commit()
    db.refresh(course)
    return serialize_course(db, course, include_structure=True)


@app.post("/admin/courses/{course_id}/submit-approval", response_model=CourseOut)
def admin_submit_course_approval(
    course_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.submit_for_approval", course_id)
    if not course_ordered_blocks(course):
        raise HTTPException(status_code=400, detail="Cannot submit a course without content blocks.")
    readiness = course_readiness(db, course)
    if not readiness.ready:
        failed = [item.label for item in readiness.items if not item.ok]
        raise HTTPException(status_code=400, detail=f"Course is not ready: {', '.join(failed)}")
    course.approval_status = ContentApprovalStatus.PENDING_APPROVAL.value
    course.submitted_for_approval_at = dt.datetime.utcnow()
    course.rejected_by_id = None
    course.rejected_at = None
    course.rejection_note = ""
    db.commit()
    db.refresh(course)
    return serialize_course(db, course, include_structure=True)


@app.post("/admin/courses/{course_id}/approval", response_model=CourseOut)
def admin_review_course_approval(
    course_id: int,
    payload: ApprovalDecisionIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.approve_publish", course_id)
    if course.created_by_id == current_user.id and not has_access(db, current_user, "course.publish", AccessScopeType.COURSE, course.id):
        raise HTTPException(status_code=403, detail="Creators cannot approve their own course without publish access.")
    if not payload.approved:
        course.approval_status = ContentApprovalStatus.REJECTED.value
        course.rejected_by_id = current_user.id
        course.rejected_at = dt.datetime.utcnow()
        course.rejection_note = payload.decision_note.strip()
        db.commit()
        db.refresh(course)
        return serialize_course(db, course, include_structure=True)
    if not course_ordered_blocks(course):
        raise HTTPException(status_code=400, detail="Cannot approve a course without content blocks.")
    course.status = CourseStatus.PUBLISHED.value
    course.visibility = CourseVisibility.PUBLIC.value
    course.approval_status = ContentApprovalStatus.PUBLISHED.value
    course.approved_by_id = current_user.id
    course.approved_at = dt.datetime.utcnow()
    course.rejected_by_id = None
    course.rejected_at = None
    course.rejection_note = ""
    course.published_at = course.published_at or dt.datetime.utcnow()
    course.updated_at = dt.datetime.utcnow()
    create_approved_course_revision(db, course, current_user)
    db.commit()
    db.refresh(course)
    return serialize_course(db, course, include_structure=True)


@app.post("/admin/courses/{course_id}/official", response_model=CourseOut)
def admin_mark_course_official(
    course_id: int,
    payload: OfficialContentIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found.")
    require_access(db, current_user, "content.mark_official", AccessScopeType.COURSE, course.id)
    if payload.official:
        course.content_origin = ContentOrigin.OFFICIAL.value
        course.official_verified_by_id = current_user.id
        course.official_verified_at = dt.datetime.utcnow()
    else:
        course.content_origin = ContentOrigin.USER_CREATED.value
        course.official_verified_by_id = None
        course.official_verified_at = None
    db.commit()
    db.refresh(course)
    return serialize_course(db, course, include_structure=True)


@app.get("/admin/courses/{course_id}/readiness", response_model=CourseReadinessOut)
def admin_course_readiness(
    course_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.view_admin", course_id)
    return course_readiness(db, course)


@app.post("/admin/courses/{course_id}/launch", response_model=CourseOut)
def admin_launch_course(
    course_id: int,
    payload: CourseLaunchIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.publish", course_id)
    readiness = course_readiness(db, course)
    if payload.access_mode != CourseVisibility.PRIVATE and not readiness.ready:
        failed = [item.label for item in readiness.items if not item.ok]
        raise HTTPException(status_code=400, detail=f"Course is not ready: {', '.join(failed)}")
    course.visibility = payload.access_mode.value
    if payload.access_mode == CourseVisibility.PRIVATE:
        course.status = CourseStatus.DRAFT.value
    else:
        course.status = CourseStatus.PUBLISHED.value
        course.published_at = course.published_at or dt.datetime.utcnow()
        course.approval_status = ContentApprovalStatus.PUBLISHED.value
        course.approved_by_id = current_user.id
        course.approved_at = dt.datetime.utcnow()
        create_approved_course_revision(db, course, current_user)
    if payload.access_mode == CourseVisibility.ASSIGNMENT_ONLY:
        existing = db.scalar(
            select(LearningAssignment)
            .where(
                LearningAssignment.target_type == LearningAssignmentTargetType.COURSE.value,
                LearningAssignment.course_id == course.id,
            )
            .order_by(LearningAssignment.id.desc())
        )
        if not payload.user_ids and not payload.group_ids and existing is None:
            raise HTTPException(status_code=400, detail="Assigned-only courses need at least one user or group.")
        assignment_payload = LearningAssignmentCreateIn(
            target_type=LearningAssignmentTargetType.COURSE,
            course_id=course.id,
            test_config_id=None,
            title=payload.title or f"Course: {course.title}",
            deadline_at=payload.deadline_at,
            required=True,
            pass_required=True,
            consume_credits=False,
            is_active=True,
            user_ids=payload.user_ids if payload.user_ids or payload.group_ids else sorted([
                recipient.recipient_id
                for recipient in existing.recipients
                if recipient.recipient_type == AssignmentRecipientType.USER.value
            ]),
            group_ids=payload.group_ids if payload.user_ids or payload.group_ids else sorted([
                recipient.recipient_id
                for recipient in existing.recipients
                if recipient.recipient_type == AssignmentRecipientType.GROUP.value
            ]),
        )
        validate_learning_assignment_target(db, assignment_payload)
        assignment = existing or LearningAssignment(target_type=LearningAssignmentTargetType.COURSE.value, course_id=course.id)
        assignment.title = assignment_payload.title
        assignment.deadline_at = assignment_payload.deadline_at
        assignment.required = assignment_payload.required
        assignment.pass_required = assignment_payload.pass_required
        assignment.consume_credits = assignment_payload.consume_credits
        assignment.is_active = assignment_payload.is_active
        if existing is None:
            db.add(assignment)
            db.flush()
        replace_learning_assignment_recipients(db, assignment, assignment_payload)
    course.updated_at = dt.datetime.utcnow()
    db.commit()
    db.refresh(course)
    return serialize_course(db, course, include_structure=True)


@app.get("/admin/courses/{course_id}/learners", response_model=list[CourseLearnerOut])
def admin_course_learners(
    course_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.view_results", course_id)
    return course_learner_rows(db, course)


@app.get("/admin/courses/{course_id}/analytics", response_model=CourseAnalyticsOut)
def admin_course_analytics(
    course_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.view_results", course_id)
    return course_analytics(db, course)


@app.get("/admin/courses/{course_id}/activity", response_model=list[CourseActivityOut])
def admin_course_activity(
    course_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.view_results", course_id)
    events = db.scalars(
        select(LearningEvent)
        .where(LearningEvent.course_id == course_id)
        .order_by(LearningEvent.created_at.desc(), LearningEvent.id.desc())
        .limit(200)
    ).all()
    users = db.scalars(select(User).where(User.id.in_({event.user_id for event in events}))).all() if events else []
    user_map = {user.id: user for user in users}
    return [
        CourseActivityOut(
            id=event.id,
            user_id=event.user_id,
            username=user_map.get(event.user_id).username if user_map.get(event.user_id) else "unknown",
            event_type=event.event_type,
            xp=int(event.xp or 0),
            block_id=event.block_id,
            test_config_id=event.test_config_id,
            attempt_id=event.attempt_id,
            metadata=parse_json_object(event.metadata_json),
            created_at=event.created_at,
        )
        for event in events
    ]


@app.get("/admin/courses/{course_id}/export")
def admin_course_export(
    course_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.view_results", course_id)
    rows = course_learner_rows(db, course)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["user_id", "username", "email", "status", "percent_complete", "enrollment_source", "deadline_at", "started_at", "completed_at", "last_activity_at"])
    for row in rows:
        writer.writerow([
            row.user_id,
            row.username,
            row.email,
            row.status.value,
            row.percent_complete,
            row.enrollment_source,
            row.deadline_at.isoformat() if row.deadline_at else "",
            row.started_at.isoformat() if row.started_at else "",
            row.completed_at.isoformat() if row.completed_at else "",
            row.last_activity_at.isoformat() if row.last_activity_at else "",
        ])
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="course_{course_id}_learners.csv"'},
    )


@app.delete("/admin/courses/{course_id}")
def admin_delete_course(
    course_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.delete", course_id)
    progress_count = db.scalar(select(func.count(CourseProgress.id)).where(CourseProgress.course_id == course_id)) or 0
    if int(progress_count) > 0:
        raise HTTPException(status_code=409, detail="Archive courses that already have learner progress.")
    db.delete(course)
    db.commit()
    return {"deleted": True}


@app.post("/admin/courses/{course_id}/chapters", response_model=CourseOut)
def admin_create_course_chapter(
    course_id: int,
    payload: CourseChapterIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = require_course_permission(db, current_user, "course.edit", course_id)
    next_position = (db.scalar(select(func.max(CourseChapter.position)).where(CourseChapter.course_id == course_id)) or 0) + 1
    chapter = CourseChapter(
        course_id=course_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        estimated_minutes=payload.estimated_minutes,
        learning_objectives_json=json.dumps(clean_text_list(payload.learning_objectives, max_len=220)),
        position=payload.position or next_position,
    )
    db.add(chapter)
    db.flush()
    db.add(CourseSection(chapter_id=chapter.id, title="New Section", position=1))
    course.updated_at = dt.datetime.utcnow()
    mark_course_changed_after_publication(course)
    db.commit()
    db.refresh(course)
    return serialize_course(db, course, include_structure=True)


@app.patch("/admin/course-chapters/{chapter_id}", response_model=CourseOut)
def admin_update_course_chapter(
    chapter_id: int,
    payload: CourseChapterIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    chapter = db.get(CourseChapter, chapter_id)
    if chapter is None:
        raise HTTPException(status_code=404, detail="Chapter not found.")
    require_course_permission(db, current_user, "course.edit", chapter.course)
    chapter.title = payload.title.strip()
    chapter.description = payload.description.strip()
    chapter.estimated_minutes = payload.estimated_minutes
    chapter.learning_objectives_json = json.dumps(clean_text_list(payload.learning_objectives, max_len=220))
    if payload.position is not None:
        chapter.position = payload.position
    chapter.course.updated_at = dt.datetime.utcnow()
    mark_course_changed_after_publication(chapter.course)
    db.commit()
    db.refresh(chapter.course)
    return serialize_course(db, chapter.course, include_structure=True)


@app.post("/admin/course-chapters/{chapter_id}/sections", response_model=CourseOut)
def admin_create_course_section(
    chapter_id: int,
    payload: CourseSectionIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    chapter = db.get(CourseChapter, chapter_id)
    if chapter is None:
        raise HTTPException(status_code=404, detail="Chapter not found.")
    require_course_permission(db, current_user, "course.edit", chapter.course)
    next_position = (db.scalar(select(func.max(CourseSection.position)).where(CourseSection.chapter_id == chapter_id)) or 0) + 1
    section = CourseSection(
        chapter_id=chapter_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        estimated_minutes=payload.estimated_minutes,
        position=payload.position or next_position,
    )
    db.add(section)
    chapter.course.updated_at = dt.datetime.utcnow()
    mark_course_changed_after_publication(chapter.course)
    db.commit()
    db.refresh(chapter.course)
    return serialize_course(db, chapter.course, include_structure=True)


@app.patch("/admin/course-sections/{section_id}", response_model=CourseOut)
def admin_update_course_section(
    section_id: int,
    payload: CourseSectionIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    section = db.get(CourseSection, section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found.")
    course = section.chapter.course
    require_course_permission(db, current_user, "course.edit", course)
    if payload.chapter_id is not None and int(payload.chapter_id) != int(section.chapter_id):
        target_chapter = db.get(CourseChapter, payload.chapter_id)
        if target_chapter is None:
            raise HTTPException(status_code=404, detail="Chapter not found.")
        if int(target_chapter.course_id) != int(course.id):
            raise HTTPException(status_code=400, detail="Sections can only move inside the same course.")
        section.chapter_id = target_chapter.id
    section.title = payload.title.strip()
    section.description = payload.description.strip()
    section.estimated_minutes = payload.estimated_minutes
    if payload.position is not None:
        section.position = payload.position
    course.updated_at = dt.datetime.utcnow()
    mark_course_changed_after_publication(course)
    db.commit()
    db.refresh(course)
    return serialize_course(db, course, include_structure=True)


@app.delete("/admin/course-sections/{section_id}")
def admin_delete_course_section(
    section_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    section = db.get(CourseSection, section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found.")
    course = section.chapter.course
    require_course_permission(db, current_user, "course.edit", course)
    block_ids = list(db.scalars(select(CourseBlock.id).where(CourseBlock.section_id == section_id)).all())
    if block_ids:
        db.execute(delete(CourseBlockProgress).where(CourseBlockProgress.block_id.in_(block_ids)))
        db.execute(delete(LearningEvent).where(LearningEvent.block_id.in_(block_ids)))
    db.delete(section)
    course.updated_at = dt.datetime.utcnow()
    mark_course_changed_after_publication(course)
    db.commit()
    return {"deleted": True}


def normalize_course_block_payload(db: Session, payload: CourseBlockIn) -> dict:
    content = dict(payload.content or {})
    if "html" in content:
        content["html"] = sanitize_rich_text_html(content.get("html", ""))
    if payload.block_type == CourseBlockType.RICH_TEXT:
        content["html"] = sanitize_rich_text_html(content.get("html", ""))
    elif payload.block_type == CourseBlockType.PROJECT:
        content["instructions"] = sanitize_rich_text_html(content.get("instructions", ""))
        content["submission_type"] = str(content.get("submission_type") or "text")[:40]
    elif payload.block_type == CourseBlockType.DISCUSSION:
        content["prompt"] = sanitize_rich_text_html(content.get("prompt", ""))
    external_url = validate_web_or_relative_url(payload.external_url) if payload.external_url else None
    if payload.asset_id is not None and db.get(Asset, payload.asset_id) is None:
        raise HTTPException(status_code=404, detail="Asset not found.")
    if payload.test_config_id is not None:
        config = db.get(TestConfig, payload.test_config_id)
        if config is None or config.published_version_id is None:
            raise HTTPException(status_code=400, detail="Course assessment blocks require a published assessment.")
    if payload.block_type == CourseBlockType.ASSESSMENT and not payload.test_config_id:
        raise HTTPException(status_code=400, detail="Assessment blocks need a published assessment.")
    if payload.block_type in {CourseBlockType.IMAGE, CourseBlockType.VIDEO, CourseBlockType.FILE} and not payload.asset_id and not external_url:
        raise HTTPException(status_code=400, detail="Media/resource blocks need an uploaded asset or external URL.")
    if payload.block_type == CourseBlockType.LINK and not external_url:
        raise HTTPException(status_code=400, detail="Link blocks need a URL.")
    if payload.block_type == CourseBlockType.EXTERNAL_TOOL and not external_url:
        raise HTTPException(status_code=400, detail="External tool blocks need a launch URL.")
    completion_rule = payload.completion_rule.strip().lower() or "manual"
    if completion_rule not in {"manual", "view", "watch_threshold", "pass_assessment", "submit", "participate", "launch"}:
        completion_rule = "manual"
    return {
        "content": content,
        "external_url": external_url,
        "completion_rule": completion_rule,
        "rubric_json": json.dumps(parse_json_object(json.dumps(payload.rubric or {}))),
    }


@app.post("/admin/course-sections/{section_id}/blocks", response_model=CourseOut)
def admin_create_course_block(
    section_id: int,
    payload: CourseBlockIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    section = db.get(CourseSection, section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found.")
    course = section.chapter.course
    require_course_permission(db, current_user, "course.edit", course)
    normalized = normalize_course_block_payload(db, payload)
    next_position = (db.scalar(select(func.max(CourseBlock.position)).where(CourseBlock.section_id == section_id)) or 0) + 1
    block = CourseBlock(
        section_id=section_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        block_type=payload.block_type.value,
        position=payload.position or next_position,
        required=payload.required,
        content_json=json.dumps(normalized["content"]),
        estimated_minutes=payload.estimated_minutes,
        alt_text=payload.alt_text.strip(),
        transcript=payload.transcript.strip(),
        source_label=payload.source_label.strip(),
        rubric_json=normalized["rubric_json"],
        completion_rule=normalized["completion_rule"],
        asset_id=payload.asset_id,
        external_url=normalized["external_url"],
        test_config_id=payload.test_config_id,
        gate_type=payload.gate_type.value if payload.block_type == CourseBlockType.ASSESSMENT else CourseGateType.NONE.value,
        completion_threshold_percent=payload.completion_threshold_percent,
        strict_media=payload.strict_media,
        max_media_violations=payload.max_media_violations,
        xp_reward=payload.xp_reward,
    )
    db.add(block)
    course.updated_at = dt.datetime.utcnow()
    mark_course_changed_after_publication(course)
    db.commit()
    db.refresh(course)
    return serialize_course(db, course, include_structure=True)


@app.patch("/admin/course-blocks/{block_id}", response_model=CourseOut)
def admin_update_course_block(
    block_id: int,
    payload: CourseBlockIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    block = db.get(CourseBlock, block_id)
    if block is None:
        raise HTTPException(status_code=404, detail="Block not found.")
    target_section = db.get(CourseSection, payload.section_id) if payload.section_id else block.section
    if target_section is None:
        raise HTTPException(status_code=404, detail="Section not found.")
    original_course = block.section.chapter.course
    target_course = target_section.chapter.course
    if int(original_course.id) != int(target_course.id):
        raise HTTPException(status_code=400, detail="Blocks can only move inside the same course.")
    require_course_permission(db, current_user, "course.edit", target_course)
    normalized = normalize_course_block_payload(db, payload)
    block.section_id = target_section.id
    block.title = payload.title.strip()
    block.description = payload.description.strip()
    block.block_type = payload.block_type.value
    if payload.position is not None:
        block.position = payload.position
    block.required = payload.required
    block.content_json = json.dumps(normalized["content"])
    block.estimated_minutes = payload.estimated_minutes
    block.alt_text = payload.alt_text.strip()
    block.transcript = payload.transcript.strip()
    block.source_label = payload.source_label.strip()
    block.rubric_json = normalized["rubric_json"]
    block.completion_rule = normalized["completion_rule"]
    block.asset_id = payload.asset_id
    block.external_url = normalized["external_url"]
    block.test_config_id = payload.test_config_id
    block.gate_type = payload.gate_type.value if payload.block_type == CourseBlockType.ASSESSMENT else CourseGateType.NONE.value
    block.completion_threshold_percent = payload.completion_threshold_percent
    block.strict_media = payload.strict_media
    block.max_media_violations = payload.max_media_violations
    block.xp_reward = payload.xp_reward
    block.updated_at = dt.datetime.utcnow()
    target_course.updated_at = dt.datetime.utcnow()
    mark_course_changed_after_publication(target_course)
    db.commit()
    db.refresh(target_course)
    return serialize_course(db, target_course, include_structure=True)


@app.delete("/admin/course-blocks/{block_id}")
def admin_delete_course_block(
    block_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    block = db.get(CourseBlock, block_id)
    if block is None:
        raise HTTPException(status_code=404, detail="Block not found.")
    course = block.section.chapter.course
    require_course_permission(db, current_user, "course.edit", course)
    db.execute(delete(CourseBlockProgress).where(CourseBlockProgress.block_id == block_id))
    db.execute(delete(LearningEvent).where(LearningEvent.block_id == block_id))
    db.delete(block)
    course.updated_at = dt.datetime.utcnow()
    mark_course_changed_after_publication(course)
    db.commit()
    return {"deleted": True}


@app.get("/admin/learning-assignments", response_model=list[LearningAssignmentOut])
def admin_list_learning_assignments(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    assignments = db.scalars(select(LearningAssignment).order_by(LearningAssignment.id.desc())).all()
    return [
        serialize_learning_assignment(db, assignment)
        for assignment in assignments
        if user_can_view_learning_assignment(db, current_user, assignment)
    ]


def validate_learning_assignment_target(db: Session, payload: LearningAssignmentCreateIn) -> None:
    if payload.target_type == LearningAssignmentTargetType.COURSE:
        course = db.get(Course, payload.course_id or 0)
        if course is None or course.status != CourseStatus.PUBLISHED.value:
            raise HTTPException(status_code=400, detail="Course assignments require a published course.")
    else:
        config = db.get(TestConfig, payload.test_config_id or 0)
        if config is None or config.published_version_id is None:
            raise HTTPException(status_code=400, detail="Assessment assignments require a published assessment.")
    if not payload.user_ids and not payload.group_ids:
        raise HTTPException(status_code=400, detail="Add at least one user or group recipient.")


def require_learning_assignment_payload_access(
    db: Session,
    current_user: User,
    payload: LearningAssignmentCreateIn,
) -> None:
    if payload.target_type == LearningAssignmentTargetType.COURSE:
        course = db.get(Course, payload.course_id or 0)
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found.")
        require_course_permission(db, current_user, "course.publish", course)
        return
    config = db.get(TestConfig, payload.test_config_id or 0)
    if config is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    require_assessment_permission(db, current_user, "assessment.publish", config)


def require_learning_assignment_access(
    db: Session,
    current_user: User,
    assignment: LearningAssignment,
) -> None:
    if assignment.target_type == LearningAssignmentTargetType.COURSE.value:
        course = db.get(Course, assignment.course_id or 0)
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found.")
        require_course_permission(db, current_user, "course.publish", course)
        return
    config = db.get(TestConfig, assignment.test_config_id or 0)
    if config is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    require_assessment_permission(db, current_user, "assessment.publish", config)


def user_can_view_learning_assignment(db: Session, current_user: User, assignment: LearningAssignment) -> bool:
    if assignment.target_type == LearningAssignmentTargetType.COURSE.value:
        return any(
            has_access(db, current_user, permission, AccessScopeType.COURSE, assignment.course_id)
            for permission in ("course.view_admin", "course.view_results", "course.publish")
        )
    return any(
        has_access(db, current_user, permission, AccessScopeType.ASSESSMENT, assignment.test_config_id)
        for permission in ("assessment.view_admin", "assessment.view_results", "assessment.publish")
    )


def replace_learning_assignment_recipients(db: Session, assignment: LearningAssignment, payload: LearningAssignmentCreateIn) -> None:
    db.execute(delete(LearningAssignmentRecipient).where(LearningAssignmentRecipient.assignment_id == assignment.id))
    for user_id in sorted({int(item) for item in payload.user_ids}):
        if db.get(User, user_id) is not None:
            db.add(LearningAssignmentRecipient(assignment_id=assignment.id, recipient_type=AssignmentRecipientType.USER.value, recipient_id=user_id))
    for group_id in sorted({int(item) for item in payload.group_ids}):
        if db.get(Group, group_id) is not None:
            db.add(LearningAssignmentRecipient(assignment_id=assignment.id, recipient_type=AssignmentRecipientType.GROUP.value, recipient_id=group_id))


@app.post("/admin/learning-assignments", response_model=LearningAssignmentOut)
def admin_create_learning_assignment(
    payload: LearningAssignmentCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    validate_learning_assignment_target(db, payload)
    require_learning_assignment_payload_access(db, current_user, payload)
    assignment = LearningAssignment(
        target_type=payload.target_type.value,
        course_id=payload.course_id if payload.target_type == LearningAssignmentTargetType.COURSE else None,
        test_config_id=payload.test_config_id if payload.target_type == LearningAssignmentTargetType.ASSESSMENT else None,
        title=payload.title.strip(),
        deadline_at=payload.deadline_at,
        required=payload.required,
        pass_required=payload.pass_required,
        consume_credits=payload.consume_credits,
        is_active=payload.is_active,
    )
    db.add(assignment)
    db.flush()
    replace_learning_assignment_recipients(db, assignment, payload)
    db.commit()
    db.refresh(assignment)
    return serialize_learning_assignment(db, assignment)


@app.patch("/admin/learning-assignments/{assignment_id}", response_model=LearningAssignmentOut)
def admin_update_learning_assignment(
    assignment_id: int,
    payload: LearningAssignmentCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    assignment = db.get(LearningAssignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Learning assignment not found.")
    require_learning_assignment_access(db, current_user, assignment)
    validate_learning_assignment_target(db, payload)
    require_learning_assignment_payload_access(db, current_user, payload)
    assignment.target_type = payload.target_type.value
    assignment.course_id = payload.course_id if payload.target_type == LearningAssignmentTargetType.COURSE else None
    assignment.test_config_id = payload.test_config_id if payload.target_type == LearningAssignmentTargetType.ASSESSMENT else None
    assignment.title = payload.title.strip()
    assignment.deadline_at = payload.deadline_at
    assignment.required = payload.required
    assignment.pass_required = payload.pass_required
    assignment.consume_credits = payload.consume_credits
    assignment.is_active = payload.is_active
    replace_learning_assignment_recipients(db, assignment, payload)
    db.commit()
    db.refresh(assignment)
    return serialize_learning_assignment(db, assignment)


@app.delete("/admin/learning-assignments/{assignment_id}")
def admin_delete_learning_assignment(
    assignment_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    assignment = db.get(LearningAssignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Learning assignment not found.")
    require_learning_assignment_access(db, current_user, assignment)
    db.delete(assignment)
    db.commit()
    return {"deleted": True}


def serialize_assignment(assignment: Assignment) -> AssignmentOut:
    user_ids = [
        int(recipient.recipient_id)
        for recipient in assignment.recipients
        if recipient.recipient_type == AssignmentRecipientType.USER.value
    ]
    group_ids = [
        int(recipient.recipient_id)
        for recipient in assignment.recipients
        if recipient.recipient_type == AssignmentRecipientType.GROUP.value
    ]
    return AssignmentOut(
        id=assignment.id,
        test_config_id=assignment.test_config_id,
        test_version_id=assignment.test_version_id,
        title=assignment.title,
        deadline_at=assignment.deadline_at,
        attempts_allowed=max(int(assignment.attempts_allowed or 1), 1),
        required=bool(assignment.required),
        pass_required=bool(assignment.pass_required),
        consume_credits=bool(assignment.consume_credits),
        is_active=bool(assignment.is_active),
        user_ids=sorted(user_ids),
        group_ids=sorted(group_ids),
    )


def require_assignment_access(db: Session, current_user: User, assignment: Assignment) -> None:
    config = db.get(TestConfig, assignment.test_config_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    require_assessment_permission(db, current_user, "assessment.publish", config)


def user_can_view_assignment(db: Session, current_user: User, assignment: Assignment) -> bool:
    return any(
        has_access(db, current_user, permission, AccessScopeType.ASSESSMENT, assignment.test_config_id)
        for permission in ("assessment.view_admin", "assessment.view_results", "assessment.publish")
    )


@app.get("/admin/assignments", response_model=list[AssignmentOut])
def admin_list_assignments(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    assignments = db.scalars(select(Assignment).order_by(Assignment.id.desc())).all()
    return [serialize_assignment(item) for item in assignments if user_can_view_assignment(db, current_user, item)]


@app.post("/admin/assignments", response_model=AssignmentOut)
def admin_create_assignment(
    payload: AssignmentCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    config = db.get(TestConfig, payload.test_config_id)
    if config is None or config.published_version_id is None:
        raise HTTPException(status_code=400, detail="Assignments require a published test.")
    require_assessment_permission(db, current_user, "assessment.publish", config)
    if not payload.user_ids and not payload.group_ids:
        raise HTTPException(status_code=400, detail="Add at least one user or group recipient.")
    assignment = Assignment(
        test_config_id=config.id,
        test_version_id=config.published_version_id,
        title=payload.title.strip(),
        deadline_at=payload.deadline_at,
        attempts_allowed=payload.attempts_allowed,
        required=payload.required,
        pass_required=payload.pass_required,
        consume_credits=payload.consume_credits,
        is_active=payload.is_active,
    )
    db.add(assignment)
    db.flush()
    for user_id in sorted({int(item) for item in payload.user_ids}):
        if db.get(User, user_id) is not None:
            db.add(
                AssignmentRecipient(
                    assignment_id=assignment.id,
                    recipient_type=AssignmentRecipientType.USER.value,
                    recipient_id=user_id,
                )
            )
    for group_id in sorted({int(item) for item in payload.group_ids}):
        if db.get(Group, group_id) is not None:
            db.add(
                AssignmentRecipient(
                    assignment_id=assignment.id,
                    recipient_type=AssignmentRecipientType.GROUP.value,
                    recipient_id=group_id,
                )
            )
    db.commit()
    db.refresh(assignment)
    return serialize_assignment(assignment)


@app.patch("/admin/assignments/{assignment_id}", response_model=AssignmentOut)
def admin_update_assignment(
    assignment_id: int,
    payload: AssignmentCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    require_assignment_access(db, current_user, assignment)
    config = db.get(TestConfig, payload.test_config_id)
    if config is None or config.published_version_id is None:
        raise HTTPException(status_code=400, detail="Assignments require a published test.")
    require_assessment_permission(db, current_user, "assessment.publish", config)
    assignment.test_config_id = config.id
    assignment.test_version_id = config.published_version_id
    assignment.title = payload.title.strip()
    assignment.deadline_at = payload.deadline_at
    assignment.attempts_allowed = payload.attempts_allowed
    assignment.required = payload.required
    assignment.pass_required = payload.pass_required
    assignment.consume_credits = payload.consume_credits
    assignment.is_active = payload.is_active
    db.execute(delete(AssignmentRecipient).where(AssignmentRecipient.assignment_id == assignment.id))
    for user_id in sorted({int(item) for item in payload.user_ids}):
        if db.get(User, user_id) is not None:
            db.add(AssignmentRecipient(assignment_id=assignment.id, recipient_type=AssignmentRecipientType.USER.value, recipient_id=user_id))
    for group_id in sorted({int(item) for item in payload.group_ids}):
        if db.get(Group, group_id) is not None:
            db.add(AssignmentRecipient(assignment_id=assignment.id, recipient_type=AssignmentRecipientType.GROUP.value, recipient_id=group_id))
    db.commit()
    db.refresh(assignment)
    return serialize_assignment(assignment)


@app.delete("/admin/assignments/{assignment_id}")
def admin_delete_assignment(
    assignment_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    require_assignment_access(db, current_user, assignment)
    db.delete(assignment)
    db.commit()
    return {"deleted": True}


@app.get("/assignments/mine", response_model=list[AssignmentUserOut])
def user_assignments(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return current_user_assignments(db, current_user)


@app.get("/learning/leaderboard", response_model=list[LearningLeaderboardOut])
def user_learning_leaderboard(
    _: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    limit: int = Query(default=25, ge=1, le=100),
):
    return learning_leaderboard(db, limit)


@app.get("/learning-assignments/mine", response_model=list[LearningAssignmentOut])
def user_learning_assignments(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return current_user_learning_assignments(db, current_user)


@app.get("/courses/catalog", response_model=list[CourseOut])
def user_course_catalog(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    courses = db.scalars(
        select(Course)
        .where(Course.status == CourseStatus.PUBLISHED.value, Course.visibility == CourseVisibility.PUBLIC.value)
        .order_by(Course.title.asc())
    ).all()
    assigned = []
    assigned_ids = {course.id for course in courses}
    for assignment in db.scalars(select(LearningAssignment).where(LearningAssignment.target_type == LearningAssignmentTargetType.COURSE.value, LearningAssignment.is_active.is_(True))).all():
        if current_user.id not in user_ids_for_learning_assignment(db, assignment) or not assignment.course_id:
            continue
        course = db.get(Course, assignment.course_id)
        if course is not None and course.id not in assigned_ids and course.status == CourseStatus.PUBLISHED.value:
            assigned.append(course)
            assigned_ids.add(course.id)
    return [serialize_course_for_learner(db, course, user=current_user, include_structure=False) for course in [*courses, *assigned]]


@app.get("/courses/{course_id}", response_model=CourseOut)
def user_get_course(
    course_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = db.get(Course, course_id)
    if course is None or not user_can_access_course(db, course, current_user):
        raise HTTPException(status_code=404, detail="Course not found.")
    return serialize_course_for_learner(db, course, user=current_user, include_structure=True)


def active_course_assignment_for_user(db: Session, course: Course, user: User) -> LearningAssignment | None:
    assignments = db.scalars(
        select(LearningAssignment).where(
            LearningAssignment.target_type == LearningAssignmentTargetType.COURSE.value,
            LearningAssignment.course_id == course.id,
            LearningAssignment.is_active.is_(True),
        )
    ).all()
    for assignment in assignments:
        if user.id in user_ids_for_learning_assignment(db, assignment):
            return assignment
    return None


@app.post("/courses/{course_id}/enroll", response_model=CourseOut)
@app.post("/courses/{course_id}/start", response_model=CourseOut)
def user_enroll_course(
    course_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = db.get(Course, course_id)
    if course is None or not user_can_access_course(db, course, current_user):
        raise HTTPException(status_code=404, detail="Course not found.")
    progress = get_course_progress(db, course, current_user, create=True)
    assignment = active_course_assignment_for_user(db, course, current_user)
    progress.enrollment_source = "assignment" if assignment else "self"
    progress.assignment_id = assignment.id if assignment else None
    progress.deadline_at = assignment.deadline_at if assignment else None
    progress.last_activity_at = dt.datetime.utcnow()
    db.commit()
    return serialize_course_for_learner(db, course, user=current_user, include_structure=True)


@app.post("/courses/{course_id}/blocks/{block_id}/progress", response_model=CourseOut)
def user_update_course_block_progress(
    course_id: int,
    block_id: int,
    payload: CourseBlockProgressIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    course = db.get(Course, course_id)
    block = db.get(CourseBlock, block_id)
    if course is None or block is None or block.section.chapter.course_id != course.id or not user_can_access_course(db, course, current_user):
        raise HTTPException(status_code=404, detail="Course block not found.")
    if course_block_is_locked(db, course, block, current_user):
        raise HTTPException(status_code=403, detail="This block is locked.")
    course_progress = get_course_progress(db, course, current_user, create=True)
    course_progress.last_activity_at = dt.datetime.utcnow()
    progress = get_block_progress(db, course, block, current_user, create=True)
    strict_tracking = bool(getattr(block, "strict_media", False))
    if payload.violation_reason and strict_tracking:
        progress.violations = int(progress.violations or 0) + 1
        award_learning_xp(
            db,
            current_user,
            event_type="activity_violation",
            xp=0,
            unique_key=f"block:{block.id}:violation:{current_user.id}:{uuid.uuid4().hex}",
            course_id=course.id,
            block_id=block.id,
            metadata={"reason": payload.violation_reason},
        )
    progress.media_position_seconds = max(int(payload.media_position_seconds or 0), int(progress.media_position_seconds or 0))
    progress.media_duration_seconds = max(int(payload.media_duration_seconds or 0), int(progress.media_duration_seconds or 0))
    progress.progress_percent = max(float(progress.progress_percent or 0.0), float(payload.progress_percent or 0.0))
    if payload.response_text is not None:
        progress.response_text = str(payload.response_text or "").strip()
    threshold = max(min(int(block.completion_threshold_percent or 95), 100), 1)
    max_violations = max(int(block.max_media_violations if block.max_media_violations is not None else course.max_media_violations), 0)
    violation_count = int(progress.violations or 0)
    below_violation_limit = (not strict_tracking) or violation_count <= max_violations
    media_block = block.block_type in {CourseBlockType.VIDEO.value, CourseBlockType.IMAGE.value, CourseBlockType.FILE.value}
    complete_requested = bool(payload.completed)
    if media_block:
        complete_requested = complete_requested and progress.progress_percent >= threshold
    complete_requested = complete_requested and below_violation_limit
    if strict_tracking and violation_count > max_violations:
        progress.status = LearningProgressStatus.FAILED.value
    elif complete_requested:
        progress.status = LearningProgressStatus.COMPLETED.value
        progress.progress_percent = max(progress.progress_percent, 100.0 if not media_block else threshold)
        progress.completed_at = progress.completed_at or dt.datetime.utcnow()
        award_learning_xp(
            db,
            current_user,
            event_type="block_completed",
            xp=max(int(block.xp_reward or 0), 0),
            unique_key=f"block:{block.id}:complete:user:{current_user.id}",
            course_id=course.id,
            block_id=block.id,
        )
    else:
        progress.status = LearningProgressStatus.IN_PROGRESS.value
    progress.updated_at = dt.datetime.utcnow()
    refresh_course_completion(db, course, current_user)
    db.commit()
    db.refresh(course)
    return serialize_course_for_learner(db, course, user=current_user, include_structure=True)


@app.post("/courses/{course_id}/assessment-blocks/{block_id}/start", response_model=TestStartOut)
def user_start_course_assessment(
    course_id: int,
    block_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    block = db.get(CourseBlock, block_id)
    if block is None or block.section.chapter.course_id != course_id or not block.test_config_id:
        raise HTTPException(status_code=404, detail="Course assessment block not found.")
    return user_start_test(
        block.test_config_id,
        current_user=current_user,
        db=db,
        assignment_id=None,
        course_block_id=block_id,
    )


@app.get("/assessments/catalog", response_model=list[TestConfigOut])
@app.get("/tests/catalog", response_model=list[TestConfigOut])
def user_list_test_catalog(
    _: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    configs = db.scalars(
        select(TestConfig)
        .where(
            TestConfig.is_active.is_(True),
            TestConfig.status == TestConfigStatus.ACTIVE.value,
            TestConfig.published_version_id.is_not(None),
        )
        .order_by(TestConfig.topic_name, TestConfig.level_name)
    ).all()
    return [
        serialized
        for config in configs
        for serialized in [serialize_test_config(config)]
        if serialized.assessment_visibility == AssessmentVisibility.PUBLIC
    ]


@app.post("/assessments/start/{test_config_id}", response_model=TestStartOut)
@app.post("/tests/start/{test_config_id}", response_model=TestStartOut)
def user_start_test(
    test_config_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    assignment_id: int | None = Query(default=None),
    course_block_id: int | None = Query(default=None),
):
    config = db.get(TestConfig, test_config_id)
    if (
        config is None
        or not config.is_active
        or config.status != TestConfigStatus.ACTIVE.value
        or config.published_version_id is None
    ):
        raise HTTPException(status_code=404, detail="Test config not found or inactive.")
    version = active_test_version(config)
    if version is None:
        version = ensure_published_version_for_legacy_config(db, config)
    if version is None or not version.version_questions:
        raise HTTPException(status_code=400, detail="This test has no published questions yet.")
    effective_visibility = getattr(version, "assessment_visibility", None) or config.assessment_visibility

    assignment = None
    consumes_credit = True
    course_context: tuple[Course, CourseBlock] | None = None
    if course_block_id is not None:
        block = db.get(CourseBlock, course_block_id)
        if block is None or block.block_type != CourseBlockType.ASSESSMENT.value or block.test_config_id != config.id:
            raise HTTPException(status_code=404, detail="Course assessment block not found.")
        course = block.section.chapter.course
        if not user_can_access_course(db, course, current_user):
            raise HTTPException(status_code=403, detail="This course is not available to you.")
        if course_block_is_locked(db, course, block, current_user):
            raise HTTPException(status_code=403, detail="This assessment is locked.")
        course_progress = get_course_progress(db, course, current_user, create=True)
        course_progress.last_activity_at = dt.datetime.utcnow()
        course_context = (course, block)
        consumes_credit = False
    if assignment_id is not None:
        assignment = db.get(Assignment, assignment_id)
        if assignment is None or assignment.test_config_id != config.id or not assignment.is_active:
            raise HTTPException(status_code=404, detail="Assignment not found.")
        if not user_can_access_assignment(db, assignment, current_user):
            raise HTTPException(status_code=403, detail="This assignment is not assigned to you.")
        if assignment.deadline_at and assignment.deadline_at < dt.datetime.utcnow():
            raise HTTPException(status_code=400, detail="Assignment deadline has passed.")
        finalized_attempts = [
            item
            for item in assignment_attempts(db, assignment.id, current_user.id)
            if item.status != AttemptStatus.IN_PROGRESS.value
        ]
        if len(finalized_attempts) >= max(int(assignment.attempts_allowed or 1), 1):
            raise HTTPException(status_code=400, detail="No assignment attempts remain.")
        if assignment.pass_required and any(item.passed and not item.disqualified and not attempt_is_abandoned(item) for item in finalized_attempts):
            raise HTTPException(status_code=400, detail="Assignment is already passed.")
        consumes_credit = bool(assignment.consume_credits)
        if assignment.test_version_id:
            assigned_version = db.get(TestVersion, assignment.test_version_id)
            if assigned_version is not None:
                version = assigned_version
    elif course_context is None and effective_visibility != AssessmentVisibility.PUBLIC.value and not user_can_view_admin_assessment(db, current_user, config):
        raise HTTPException(status_code=403, detail="This assessment is not available in the public catalog.")
    if consumes_credit and current_user.credits < 1:
        raise HTTPException(status_code=402, detail="Insufficient credits. 1 credit is required per test try.")

    randomizer = secrets.SystemRandom()
    selected_rows = select_version_questions_for_attempt(version, randomizer)
    if not selected_rows:
        raise HTTPException(status_code=400, detail="No questions are available for this test.")

    if consumes_credit:
        current_user.credits -= 1
    attempt = Attempt(
        user_id=current_user.id,
        test_config_id=config.id,
        test_version_id=version.id,
        assignment_id=assignment.id if assignment else None,
        status=AttemptStatus.IN_PROGRESS.value,
        total_questions=len(selected_rows),
        max_score=sum(max(int(row.question_version.points or 1), 1) for row in selected_rows),
    )
    db.add(attempt)
    db.flush()
    if course_context is not None:
        course, block = course_context
        block_progress = get_block_progress(db, course, block, current_user, create=True)
        block_progress.status = LearningProgressStatus.IN_PROGRESS.value
        block_progress.attempt_id = attempt.id
        block_progress.updated_at = dt.datetime.utcnow()

    questions_out = []
    variant_questions = []
    for row in selected_rows:
        question_version = row.question_version
        options = parse_options(question_version.options_json, question_version.correct_index)
        option_index_map = list(range(len(options)))
        if version.shuffle_options and len(option_index_map) > 1:
            randomizer.shuffle(option_index_map)
        display_options = [options[index] for index in option_index_map]
        variant_questions.append(
            {
                "id": row.source_question_id,
                "question_version_id": question_version.id,
                "test_version_question_id": row.id,
                "option_index_map": option_index_map,
                "section_title": row.section_title,
                "section_position": row.section_position,
                "display_order": row.display_order,
            }
        )
        questions_out.append(
            QuestionPublicOut(
                id=row.source_question_id,
                section_id=row.source_section_id,
                section_title=row.section_title,
                question_text=question_version.question_text,
                question_type=parse_question_type(question_version.question_type),
                points=max(int(question_version.points or 1), 1),
                options=display_options,
            )
        )
    attempt.question_variants_json = json.dumps({"questions": variant_questions})
    db.commit()
    db.refresh(attempt)
    return TestStartOut(
        attempt_id=attempt.id,
        duration_seconds=version.duration_seconds,
        passing_percent=version.passing_percent,
        remaining_credits=current_user.credits,
        max_cheat_violations=max(int(version.max_cheat_violations or MAX_CHEAT_VIOLATIONS), 1),
        questions=questions_out,
        sections=version_sections_out(version, selected_rows),
        assignment_id=assignment.id if assignment else None,
    )


@app.post("/assessments/submit/{attempt_id}", response_model=SubmitAttemptOut)
@app.post("/tests/submit/{attempt_id}", response_model=SubmitAttemptOut)
def user_submit_test(
    attempt_id: int,
    payload: SubmitAttemptIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    attempt = db.get(Attempt, attempt_id)
    if attempt is None or attempt.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Attempt not found.")
    if attempt.status != AttemptStatus.IN_PROGRESS.value:
        raise HTTPException(status_code=400, detail="Attempt is already finalized.")

    config = db.get(TestConfig, attempt.test_config_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Test config not found.")

    variant_rows = parse_attempt_variants(attempt.question_variants_json)
    if not variant_rows:
        raise HTTPException(status_code=400, detail="Attempt question snapshot is missing.")

    db.execute(delete(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id))
    version = db.get(TestVersion, attempt.test_version_id) if attempt.test_version_id else active_test_version(config)
    qv_ids = [
        int(row.get("question_version_id"))
        for row in variant_rows
        if isinstance(row, dict) and str(row.get("question_version_id", "")).isdigit()
    ]
    question_versions = db.scalars(select(QuestionVersion).where(QuestionVersion.id.in_(qv_ids))).all() if qv_ids else []
    question_version_map = {item.id: item for item in question_versions}
    tvq_ids = [
        int(row.get("test_version_question_id"))
        for row in variant_rows
        if isinstance(row, dict) and str(row.get("test_version_question_id", "")).isdigit()
    ]
    tvq_rows = db.scalars(select(TestVersionQuestion).where(TestVersionQuestion.id.in_(tvq_ids))).all() if tvq_ids else []
    tvq_map = {item.id: item for item in tvq_rows}

    score = 0
    max_score = 0
    total_questions = len(variant_rows)
    answer_map = payload.answers
    time_map = payload.time_spent_seconds or {}

    for display_index, row in enumerate(variant_rows, start=1):
        try:
            source_question_id = int(row.get("id"))
        except (AttributeError, TypeError, ValueError):
            continue
        question_version_id = int(row.get("question_version_id") or 0) if isinstance(row, dict) else 0
        question_version = question_version_map.get(question_version_id)
        if question_version is None:
            question = db.get(Question, source_question_id)
            if question is None:
                continue
            question_version = ensure_question_version(db, question)
        test_version_question_id = int(row.get("test_version_question_id") or 0) if isinstance(row, dict) else 0
        tvq = tvq_map.get(test_version_question_id)
        section_title = str(row.get("section_title") or (tvq.section_title if tvq else "Main Section"))
        section_position = int(row.get("section_position") or (tvq.section_position if tvq else 1) or 1)
        display_order = int(row.get("display_order") or display_index)
        question_type = parse_question_type(question_version.question_type)
        options, correct_indices, accepted_answers = parse_question_details(
            question_version.options_json,
            question_version.correct_index,
        )
        points = max(int(question_version.points or 1), 1)
        max_score += points
        selected_raw = answer_map.get(source_question_id, "" if question_type == QuestionType.OPEN_QUESTION else -1)
        option_map = row.get("option_index_map") if isinstance(row, dict) else None
        if not isinstance(option_map, list) or len(option_map) != len(options):
            option_map = list(range(len(options)))

        if question_type == QuestionType.OPEN_QUESTION:
            selected_answer = normalize_answer_text(selected_raw) if isinstance(selected_raw, str) else ""
            accepted = {normalize_answer_text(answer) for answer in accepted_answers}
            is_correct = bool(selected_answer and selected_answer in accepted)
            awarded = points if is_correct else 0
            if is_correct:
                score += points
            selected_payload, _, open_text = selected_answer_payload(question_type, selected_raw, options, option_map)
            save_attempt_answer_row(
                db,
                attempt,
                question_id=source_question_id,
                question_version_id=question_version.id,
                test_version_question_id=test_version_question_id or None,
                section_id=tvq.source_section_id if tvq else question_version.section_id,
                section_title=section_title,
                section_position=section_position,
                display_order=display_order,
                question_text=question_version.question_text,
                question_type=question_type,
                selected_payload=selected_payload,
                correct_payload=correct_answer_payload(question_type, options, correct_indices, accepted_answers),
                open_answer_text=open_text,
                is_correct=is_correct,
                awarded_points=awarded,
                max_points=points,
                time_spent_seconds=int(time_map.get(str(source_question_id), time_map.get(source_question_id, 0)) or 0),
            )
            continue

        selected_payload, selected_original_indices, _ = selected_answer_payload(
            question_type,
            selected_raw,
            options,
            option_map,
        )
        is_correct = selected_original_indices == correct_indices
        awarded = points if is_correct else 0
        if is_correct:
            score += points
        save_attempt_answer_row(
            db,
            attempt,
            question_id=source_question_id,
            question_version_id=question_version.id,
            test_version_question_id=test_version_question_id or None,
            section_id=tvq.source_section_id if tvq else question_version.section_id,
            section_title=section_title,
            section_position=section_position,
            display_order=display_order,
            question_text=question_version.question_text,
            question_type=question_type,
            selected_payload=selected_payload,
            correct_payload=correct_answer_payload(question_type, options, correct_indices, accepted_answers),
            open_answer_text=None,
            is_correct=is_correct,
            awarded_points=awarded,
            max_points=points,
            time_spent_seconds=int(time_map.get(str(source_question_id), time_map.get(source_question_id, 0)) or 0),
        )

    max_score = max(max_score, 1)
    success_percent = (score / max_score) * 100
    passing_percent = version.passing_percent if version else config.passing_percent
    passed = success_percent >= passing_percent
    attempt.score = score
    attempt.total_questions = total_questions
    attempt.max_score = max_score
    attempt.passed = passed
    attempt.status = AttemptStatus.COMPLETED.value if passed else AttemptStatus.FAILED.value
    attempt.ended_at = dt.datetime.utcnow()
    issue_awards_for_attempt(db, attempt, current_user, config, version, success_percent)
    linked_block_progress = db.scalars(select(CourseBlockProgress).where(CourseBlockProgress.attempt_id == attempt.id)).all()
    for block_progress in linked_block_progress:
        course = db.get(Course, block_progress.course_id)
        block = db.get(CourseBlock, block_progress.block_id)
        if course is None or block is None:
            continue
        course_progress = get_course_progress(db, course, current_user, create=True)
        course_progress.last_activity_at = dt.datetime.utcnow()
        if passed and not attempt.disqualified:
            block_progress.status = LearningProgressStatus.COMPLETED.value
            block_progress.progress_percent = 100.0
            block_progress.completed_at = block_progress.completed_at or dt.datetime.utcnow()
            award_learning_xp(
                db,
                current_user,
                event_type="assessment_gate_passed",
                xp=max(int(block.xp_reward or 0), 0),
                unique_key=f"block:{block.id}:assessment-pass:user:{current_user.id}",
                course_id=course.id,
                block_id=block.id,
                test_config_id=config.id,
                attempt_id=attempt.id,
            )
        else:
            block_progress.status = LearningProgressStatus.FAILED.value
        block_progress.updated_at = dt.datetime.utcnow()
        refresh_course_completion(db, course, current_user)
    db.commit()

    if passed:
        send_pass_notification_email(
            to_email=current_user.email,
            username=current_user.username,
            topic_name=config.topic_name,
            level_name=config.level_name,
            score_text=f"{score}/{max_score}",
        )

    db.refresh(current_user)
    return SubmitAttemptOut(
        attempt_id=attempt.id,
        passed=passed,
        score=score,
        total_questions=total_questions,
        max_score=max_score,
        success_percent=round(success_percent, 2),
        remaining_credits=current_user.credits,
        disqualified=attempt.disqualified,
        review_available=True,
    )


@app.post("/assessments/abandon/{attempt_id}", response_model=SubmitAttemptOut)
@app.post("/tests/abandon/{attempt_id}", response_model=SubmitAttemptOut)
def user_abandon_test(
    attempt_id: int,
    payload: AbandonAttemptIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    attempt = db.get(Attempt, attempt_id)
    if attempt is None or attempt.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Attempt not found.")
    if attempt.status != AttemptStatus.IN_PROGRESS.value:
        raise HTTPException(status_code=400, detail="Attempt is already finalized.")

    variant_rows = parse_attempt_variants(attempt.question_variants_json)
    attempt.score = 0
    attempt.total_questions = max(int(attempt.total_questions or 0), len(variant_rows))
    attempt.max_score = max(int(attempt.max_score or 0), int(attempt.total_questions or 0), 1)
    attempt.passed = False
    attempt.disqualified = False
    attempt.status = AttemptStatus.ABANDONED.value
    attempt.ended_at = dt.datetime.utcnow()

    linked_block_progress = db.scalars(select(CourseBlockProgress).where(CourseBlockProgress.attempt_id == attempt.id)).all()
    for block_progress in linked_block_progress:
        course = db.get(Course, block_progress.course_id)
        block = db.get(CourseBlock, block_progress.block_id)
        if course is None or block is None:
            continue
        course_progress = get_course_progress(db, course, current_user, create=True)
        course_progress.last_activity_at = dt.datetime.utcnow()
        block_progress.status = LearningProgressStatus.ABANDONED.value
        block_progress.progress_percent = 0.0
        block_progress.updated_at = dt.datetime.utcnow()
        refresh_course_completion(db, course, current_user)

    award_learning_xp(
        db,
        current_user,
        event_type="assessment_abandoned",
        xp=0,
        unique_key=f"attempt:{attempt.id}:abandoned:user:{current_user.id}",
        test_config_id=attempt.test_config_id,
        attempt_id=attempt.id,
        metadata={"reason": payload.reason},
    )
    db.commit()
    db.refresh(current_user)
    return SubmitAttemptOut(
        attempt_id=attempt.id,
        passed=False,
        score=0,
        total_questions=attempt.total_questions,
        max_score=question_max_score(attempt),
        success_percent=0.0,
        remaining_credits=current_user.credits,
        disqualified=False,
        abandoned=True,
        review_available=False,
    )


@app.get("/attempts/{attempt_id}/review", response_model=AttemptReviewOut)
def attempt_review(
    attempt_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    attempt = db.get(Attempt, attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="Attempt not found.")
    if attempt.user_id != current_user.id and not has_access(db, current_user, "assessment.review_attempts", AccessScopeType.ASSESSMENT, attempt.test_config_id):
        raise HTTPException(status_code=403, detail="You do not have permission to view this attempt.")
    if attempt.status == AttemptStatus.IN_PROGRESS.value:
        raise HTTPException(status_code=400, detail="Attempt is still in progress.")
    return build_attempt_review(db, attempt)


@app.post("/tests/violation/{attempt_id}", response_model=CheatViolationOut)
def user_report_test_violation(
    attempt_id: int,
    payload: CheatViolationIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    attempt = db.get(Attempt, attempt_id)
    if attempt is None or attempt.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Attempt not found.")

    if attempt.status != AttemptStatus.IN_PROGRESS.value:
        config = db.get(TestConfig, attempt.test_config_id)
        max_violations = max(int((config.max_cheat_violations if config else None) or MAX_CHEAT_VIOLATIONS), 1)
        db.refresh(current_user)
        result = SubmitAttemptOut(
            attempt_id=attempt.id,
            passed=attempt.passed,
            score=attempt.score,
            total_questions=attempt.total_questions,
            max_score=question_max_score(attempt),
            success_percent=0.0 if attempt.disqualified else round((attempt.score / question_max_score(attempt)) * 100, 2),
            remaining_credits=current_user.credits,
            disqualified=attempt.disqualified,
        )
        return CheatViolationOut(
            attempt_id=attempt.id,
            violations=int(attempt.cheat_violations or 0),
            max_violations=max_violations,
            failed=attempt.disqualified or attempt.status == AttemptStatus.FAILED.value,
            result=result,
        )

    config = db.get(TestConfig, attempt.test_config_id)
    max_violations = max(int((config.max_cheat_violations if config else None) or MAX_CHEAT_VIOLATIONS), 1)
    attempt.cheat_violations = int(attempt.cheat_violations or 0) + 1
    failed = attempt.cheat_violations >= max_violations
    result = None
    if failed:
        attempt.score = 0
        attempt.total_questions = max(int(attempt.total_questions or 0), len(parse_attempt_variants(attempt.question_variants_json)))
        attempt.max_score = question_max_score(attempt)
        attempt.passed = False
        attempt.disqualified = True
        attempt.status = AttemptStatus.FAILED.value
        attempt.ended_at = dt.datetime.utcnow()

    db.commit()
    db.refresh(current_user)
    db.refresh(attempt)
    if failed:
        result = SubmitAttemptOut(
            attempt_id=attempt.id,
            passed=False,
            score=0,
            total_questions=attempt.total_questions,
            max_score=question_max_score(attempt),
            success_percent=0.0,
            remaining_credits=current_user.credits,
            disqualified=True,
        )

    return CheatViolationOut(
        attempt_id=attempt.id,
        violations=attempt.cheat_violations,
        max_violations=max_violations,
        failed=failed,
        result=result,
    )


@app.get("/social/dashboard", response_model=SocialDashboardOut)
def social_dashboard(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return build_social_dashboard(db, current_user)


@app.get("/social/tests/{test_config_id}/results", response_model=list[TestResultHistoryOut])
def social_test_results(
    test_config_id: int,
    _: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    config = db.get(TestConfig, test_config_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Test config not found.")

    attempts = db.scalars(
        select(Attempt)
        .where(Attempt.test_config_id == test_config_id, Attempt.status != AttemptStatus.IN_PROGRESS.value)
        .order_by(Attempt.ended_at.desc(), Attempt.id.desc())
    ).all()
    user_ids = {item.user_id for item in attempts}
    users = db.scalars(select(User).where(User.id.in_(user_ids))).all() if user_ids else []
    user_map = {item.id: item for item in users}

    results = []
    for attempt in attempts:
        user = user_map.get(attempt.user_id)
        if user is None:
            continue
        total = question_max_score(attempt)
        success_percent = 0.0 if attempt.disqualified or attempt_is_abandoned(attempt) else (attempt.score / total) * 100
        results.append(
            TestResultHistoryOut(
                attempt_id=attempt.id,
                user_id=user.id,
                username=user.username,
                role=UserRole(user.role),
                test_config_id=config.id,
                topic_name=config.topic_name,
                level_name=config.level_name,
                passing_percent=config.passing_percent,
                score=attempt.score,
                total_questions=attempt.total_questions,
                max_score=total,
                passed=bool(attempt.passed and not attempt.disqualified and not attempt_is_abandoned(attempt)),
                disqualified=bool(attempt.disqualified),
                abandoned=attempt_is_abandoned(attempt),
                success_percent=round(success_percent, 2),
                ended_at=attempt.ended_at,
            )
        )
    return results


@app.get("/social/comments", response_model=list[SocialCommentOut])
def social_list_comments(
    _: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    test_config_id: int | None = Query(default=None),
):
    query = select(TestComment).order_by(TestComment.created_at.desc(), TestComment.id.desc())
    if test_config_id is not None:
        query = query.where(TestComment.test_config_id == test_config_id)
    comments = db.scalars(query.limit(200)).all()
    if not comments:
        return []
    user_ids = {item.user_id for item in comments}
    users = db.scalars(select(User).where(User.id.in_(user_ids))).all()
    user_map = {item.id: item for item in users}
    return [serialize_social_comment(item, user_map.get(item.user_id)) for item in comments]


@app.post("/social/tests/{test_config_id}/comments", response_model=SocialCommentOut)
def social_add_comment(
    test_config_id: int,
    payload: SocialCommentCreateIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    config = db.get(TestConfig, test_config_id)
    if config is None or not config.is_active:
        raise HTTPException(status_code=404, detail="Test config not found.")
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Comment cannot be empty.")
    comment = TestComment(
        test_config_id=test_config_id,
        user_id=current_user.id,
        content=content,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return serialize_social_comment(comment, current_user)


@app.post("/social/follow/{target_user_id}")
def social_follow_user(
    target_user_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    if target_user_id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot follow yourself.")
    target_user = db.get(User, target_user_id)
    if target_user is None or not target_user.is_active:
        raise HTTPException(status_code=404, detail="Target user not found.")
    existing = db.scalar(
        select(UserFollow).where(
            UserFollow.follower_id == current_user.id,
            UserFollow.following_id == target_user_id,
        )
    )
    if existing is None:
        db.add(UserFollow(follower_id=current_user.id, following_id=target_user_id))
        db.commit()
    return {"following": True, "target_user_id": target_user_id}


@app.delete("/social/follow/{target_user_id}")
def social_unfollow_user(
    target_user_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    follow = db.scalar(
        select(UserFollow).where(
            UserFollow.follower_id == current_user.id,
            UserFollow.following_id == target_user_id,
        )
    )
    if follow is not None:
        db.delete(follow)
        db.commit()
    return {"following": False, "target_user_id": target_user_id}


@app.get("/profile/me", response_model=ProfileStatsOut)
def profile_me(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    tests_done, passed_tests, failed_tests, disqualified_tests, abandoned_tests, success_rate = profile_attempt_totals(db, current_user)
    awards = db.scalars(
        select(Award).where(Award.user_id == current_user.id).order_by(Award.issued_at.desc(), Award.id.desc())
    ).all()
    return ProfileStatsOut(
        user=serialize_user(current_user),
        tests_done=tests_done,
        passed_tests=passed_tests,
        failed_tests=failed_tests,
        disqualified_tests=disqualified_tests,
        abandoned_tests=abandoned_tests,
        success_rate_percent=success_rate,
        awards=[serialize_award(award) for award in awards],
    )


@app.get("/account/settings", response_model=AccountSettingsOut)
def account_settings(
    current_user: Annotated[User, Depends(get_current_user)],
):
    return serialize_account_settings(current_user)


@app.patch("/account/settings", response_model=AccountSettingsOut)
def update_account_settings(
    payload: AccountSettingsIn,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    if "profile_public" in payload.model_fields_set:
        current_user.profile_public = bool(payload.profile_public)
    if "profile_picture_url" in payload.model_fields_set:
        profile_picture_url = sanitize_profile_picture_url(payload.profile_picture_url)
        if profile_picture_url != current_user.profile_picture_url:
            remove_local_profile_picture(current_user.profile_picture_url)
        current_user.profile_picture_url = profile_picture_url
    if "show_public_awards" in payload.model_fields_set:
        apply_public_award_visibility(db, current_user, bool(payload.show_public_awards))
    if "public_profile_headline" in payload.model_fields_set:
        current_user.public_profile_headline = clean_public_text(payload.public_profile_headline)
    if "public_profile_bio" in payload.model_fields_set:
        current_user.public_profile_bio = clean_public_text(payload.public_profile_bio)
    if "public_profile_background_url" in payload.model_fields_set:
        background_url = sanitize_public_profile_image_url(payload.public_profile_background_url)
        if background_url != current_user.public_profile_background_url:
            remove_local_profile_picture(current_user.public_profile_background_url)
        current_user.public_profile_background_url = background_url
    if "public_profile_page_background_url" in payload.model_fields_set:
        page_background_url = sanitize_public_profile_image_url(payload.public_profile_page_background_url)
        if page_background_url != current_user.public_profile_page_background_url:
            remove_local_profile_picture(current_user.public_profile_page_background_url)
        current_user.public_profile_page_background_url = page_background_url
    if "public_profile_accent_color" in payload.model_fields_set:
        current_user.public_profile_accent_color = sanitize_public_accent_color(payload.public_profile_accent_color)
    if "public_profile_page_background_color" in payload.model_fields_set:
        current_user.public_profile_page_background_color = sanitize_public_color(payload.public_profile_page_background_color, "Page background color")
    if "public_profile_panel_color" in payload.model_fields_set:
        current_user.public_profile_panel_color = sanitize_public_color(payload.public_profile_panel_color, "Panel color")
    if "public_profile_text_color" in payload.model_fields_set:
        current_user.public_profile_text_color = sanitize_public_color(payload.public_profile_text_color, "Text color")
    if "public_profile_muted_color" in payload.model_fields_set:
        current_user.public_profile_muted_color = sanitize_public_color(payload.public_profile_muted_color, "Muted text color")
    if "public_profile_border_color" in payload.model_fields_set:
        current_user.public_profile_border_color = sanitize_public_color(payload.public_profile_border_color, "Border color")
    if "public_profile_success_color" in payload.model_fields_set:
        current_user.public_profile_success_color = sanitize_public_color(payload.public_profile_success_color, "Success color")
    if "public_profile_failure_color" in payload.model_fields_set:
        current_user.public_profile_failure_color = sanitize_public_color(payload.public_profile_failure_color, "Failure color")
    if "public_profile_warning_color" in payload.model_fields_set:
        current_user.public_profile_warning_color = sanitize_public_color(payload.public_profile_warning_color, "Warning color")
    if "public_profile_banner_overlay_color" in payload.model_fields_set:
        current_user.public_profile_banner_overlay_color = sanitize_public_color(payload.public_profile_banner_overlay_color, "Banner overlay color")
    if "public_profile_panel_opacity" in payload.model_fields_set:
        current_user.public_profile_panel_opacity = sanitize_public_profile_int(payload.public_profile_panel_opacity, "Panel opacity", 55, 100) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_panel_opacity"]
    if "public_profile_block_opacity" in payload.model_fields_set:
        current_user.public_profile_block_opacity = sanitize_public_profile_int(payload.public_profile_block_opacity, "Block opacity", 20, 100) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_block_opacity"]
    if "public_profile_background_dim" in payload.model_fields_set:
        current_user.public_profile_background_dim = sanitize_public_profile_int(payload.public_profile_background_dim, "Background dim", 0, 90) or 0
    if "public_profile_background_blur" in payload.model_fields_set:
        current_user.public_profile_background_blur = sanitize_public_profile_int(payload.public_profile_background_blur, "Background blur", 0, 20) or 0
    if "public_profile_banner_height" in payload.model_fields_set:
        current_user.public_profile_banner_height = sanitize_public_profile_int(payload.public_profile_banner_height, "Banner height", 80, 320) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_height"]
    if "public_profile_banner_opacity" in payload.model_fields_set:
        current_user.public_profile_banner_opacity = sanitize_public_profile_int(payload.public_profile_banner_opacity, "Banner opacity", 0, 100) or 0
    if "public_profile_banner_depth" in payload.model_fields_set:
        current_user.public_profile_banner_depth = sanitize_public_profile_int(payload.public_profile_banner_depth, "Banner depth", 120, 900) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_banner_depth"]
    if "public_profile_card_radius" in payload.model_fields_set:
        current_user.public_profile_card_radius = sanitize_public_profile_int(payload.public_profile_card_radius, "Card radius", 0, 20) or 0
    if "public_profile_content_width" in payload.model_fields_set:
        current_user.public_profile_content_width = sanitize_public_profile_int(payload.public_profile_content_width, "Content width", 760, 1400) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_content_width"]
    if "public_profile_section_gap" in payload.model_fields_set:
        current_user.public_profile_section_gap = sanitize_public_profile_int(payload.public_profile_section_gap, "Section gap", 8, 32) or PUBLIC_PROFILE_NUMERIC_DEFAULTS["public_profile_section_gap"]
    if "public_profile_avatar_shape" in payload.model_fields_set:
        current_user.public_profile_avatar_shape = sanitize_public_avatar_shape(payload.public_profile_avatar_shape)
    if "public_profile_animation_style" in payload.model_fields_set:
        current_user.public_profile_animation_style = sanitize_public_animation_style(payload.public_profile_animation_style)
    if "public_profile_section_order" in payload.model_fields_set:
        current_user.public_profile_section_order = sanitize_public_section_order(payload.public_profile_section_order)
    if "public_profile_section_layout" in payload.model_fields_set:
        current_user.public_profile_section_layout = sanitize_public_section_layout(payload.public_profile_section_layout)
    if "public_profile_show_avatar" in payload.model_fields_set:
        current_user.public_profile_show_avatar = bool(payload.public_profile_show_avatar)
    if "public_profile_show_banner" in payload.model_fields_set:
        current_user.public_profile_show_banner = bool(payload.public_profile_show_banner)
    if "public_profile_show_bio" in payload.model_fields_set:
        current_user.public_profile_show_bio = bool(payload.public_profile_show_bio)
    if "public_profile_show_stats" in payload.model_fields_set:
        legacy_stats_visible = bool(payload.public_profile_show_stats)
        current_user.public_profile_show_stats = legacy_stats_visible
        current_user.public_profile_show_score = legacy_stats_visible
        current_user.public_profile_show_outcomes = legacy_stats_visible
        current_user.public_profile_show_totals = legacy_stats_visible
    if "public_profile_show_score" in payload.model_fields_set:
        current_user.public_profile_show_score = bool(payload.public_profile_show_score)
    if "public_profile_show_outcomes" in payload.model_fields_set:
        current_user.public_profile_show_outcomes = bool(payload.public_profile_show_outcomes)
    if "public_profile_show_totals" in payload.model_fields_set:
        current_user.public_profile_show_totals = bool(payload.public_profile_show_totals)
    if {"public_profile_show_score", "public_profile_show_outcomes", "public_profile_show_totals"} & payload.model_fields_set:
        current_user.public_profile_show_stats = any((
            bool(current_user.public_profile_show_score),
            bool(current_user.public_profile_show_outcomes),
            bool(current_user.public_profile_show_totals),
        ))
    if "public_profile_show_topics" in payload.model_fields_set:
        current_user.public_profile_show_topics = bool(payload.public_profile_show_topics)
    if "public_profile_show_recent" in payload.model_fields_set:
        current_user.public_profile_show_recent = bool(payload.public_profile_show_recent)
    if "public_profile_recent_attempts_limit" in payload.model_fields_set:
        current_user.public_profile_recent_attempts_limit = sanitize_public_profile_int(
            payload.public_profile_recent_attempts_limit,
            "Recent attempts shown",
            1,
            PUBLIC_PROFILE_RECENT_ATTEMPTS_MAX,
        ) or PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT
    if "public_profile_show_weekly" in payload.model_fields_set:
        current_user.public_profile_show_weekly = bool(payload.public_profile_show_weekly)
    if "public_profile_show_email" in payload.model_fields_set:
        current_user.public_profile_show_email = bool(payload.public_profile_show_email)
    if "public_profile_show_role" in payload.model_fields_set:
        current_user.public_profile_show_role = bool(payload.public_profile_show_role)
    db.commit()
    db.refresh(current_user)
    return serialize_account_settings(current_user)


@app.post("/account/profile-picture", response_model=AccountSettingsOut)
async def upload_account_profile_picture(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
):
    content = await file.read()
    extension = validate_profile_picture_upload(content, file.content_type or "")
    os.makedirs(PROFILE_PICTURE_DIR, exist_ok=True)
    filename = f"user_{current_user.id}_{secrets.token_hex(8)}.{extension}"
    directory = os.path.abspath(PROFILE_PICTURE_DIR)
    path = os.path.abspath(os.path.join(directory, filename))
    if not path.startswith(f"{directory}{os.sep}"):
        raise HTTPException(status_code=400, detail="Profile image path is not valid.")
    with open(path, "wb") as handle:
        handle.write(content)
    remove_local_profile_picture(current_user.profile_picture_url)
    current_user.profile_picture_url = f"{PROFILE_PICTURE_WEB_PREFIX}{filename}"
    db.commit()
    db.refresh(current_user)
    return serialize_account_settings(current_user)


@app.post("/account/profile-background", response_model=AccountSettingsOut)
async def upload_account_profile_background(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
):
    content = await file.read()
    extension = validate_profile_picture_upload(content, file.content_type or "")
    os.makedirs(PROFILE_PICTURE_DIR, exist_ok=True)
    filename = f"user_{current_user.id}_background_{secrets.token_hex(8)}.{extension}"
    directory = os.path.abspath(PROFILE_PICTURE_DIR)
    path = os.path.abspath(os.path.join(directory, filename))
    if not path.startswith(f"{directory}{os.sep}"):
        raise HTTPException(status_code=400, detail="Profile background path is not valid.")
    with open(path, "wb") as handle:
        handle.write(content)
    remove_local_profile_picture(current_user.public_profile_background_url)
    current_user.public_profile_background_url = f"{PROFILE_PICTURE_WEB_PREFIX}{filename}"
    db.commit()
    db.refresh(current_user)
    return serialize_account_settings(current_user)


@app.post("/account/profile-page-background", response_model=AccountSettingsOut)
async def upload_account_profile_page_background(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
):
    content = await file.read()
    extension = validate_profile_picture_upload(content, file.content_type or "")
    os.makedirs(PROFILE_PICTURE_DIR, exist_ok=True)
    filename = f"user_{current_user.id}_page_background_{secrets.token_hex(8)}.{extension}"
    directory = os.path.abspath(PROFILE_PICTURE_DIR)
    path = os.path.abspath(os.path.join(directory, filename))
    if not path.startswith(f"{directory}{os.sep}"):
        raise HTTPException(status_code=400, detail="Profile page background path is not valid.")
    with open(path, "wb") as handle:
        handle.write(content)
    remove_local_profile_picture(current_user.public_profile_page_background_url)
    current_user.public_profile_page_background_url = f"{PROFILE_PICTURE_WEB_PREFIX}{filename}"
    db.commit()
    db.refresh(current_user)
    return serialize_account_settings(current_user)


@app.get("/profiles/{username}", response_model=PublicProfileOut)
def public_profile(username: str, db: Annotated[Session, Depends(get_db)]):
    clean_username = username.strip()
    if not clean_username:
        raise HTTPException(status_code=404, detail="User not found.")
    user = db.scalar(select(User).where(func.lower(User.username) == clean_username.lower()))
    if user is None or not user.is_active:
        raise HTTPException(status_code=404, detail="User not found.")
    if not user.profile_public:
        return PublicProfileOut(
            username=user.username,
            profile_picture_url=servable_profile_image_url(user.profile_picture_url),
            profile_public=False,
            message="User profile is private.",
        )

    tests_done, passed_tests, failed_tests, disqualified_tests, abandoned_tests, success_rate = profile_attempt_totals(db, user)
    awards: list[Award] = []
    if user.show_public_awards:
        awards = db.scalars(
            select(Award)
            .where(Award.user_id == user.id, Award.public_visible.is_(True))
            .order_by(Award.issued_at.desc(), Award.id.desc())
        ).all()
    metrics = public_profile_metrics(db, user)
    return PublicProfileOut(
        username=user.username,
        email=user.email if user.public_profile_show_email else None,
        role=UserRole(user.role) if user.public_profile_show_role else None,
        profile_picture_url=servable_profile_image_url(user.profile_picture_url) if user.public_profile_show_avatar else None,
        profile_public=True,
        show_public_awards=bool(user.show_public_awards),
        public_profile_headline=user.public_profile_headline,
        public_profile_bio=user.public_profile_bio if user.public_profile_show_bio else None,
        public_profile_background_url=servable_profile_image_url(user.public_profile_background_url) if user.public_profile_show_banner else None,
        public_profile_page_background_url=servable_profile_image_url(user.public_profile_page_background_url),
        public_profile_accent_color=user.public_profile_accent_color,
        public_profile_page_background_color=user.public_profile_page_background_color,
        public_profile_panel_color=user.public_profile_panel_color,
        public_profile_text_color=user.public_profile_text_color,
        public_profile_muted_color=getattr(user, "public_profile_muted_color", None),
        public_profile_border_color=getattr(user, "public_profile_border_color", None),
        public_profile_success_color=getattr(user, "public_profile_success_color", None),
        public_profile_failure_color=getattr(user, "public_profile_failure_color", None),
        public_profile_warning_color=getattr(user, "public_profile_warning_color", None),
        public_profile_banner_overlay_color=getattr(user, "public_profile_banner_overlay_color", None),
        public_profile_panel_opacity=public_profile_number(user, "public_profile_panel_opacity"),
        public_profile_block_opacity=public_profile_number(user, "public_profile_block_opacity"),
        public_profile_background_dim=public_profile_number(user, "public_profile_background_dim"),
        public_profile_background_blur=public_profile_number(user, "public_profile_background_blur"),
        public_profile_banner_height=public_profile_number(user, "public_profile_banner_height"),
        public_profile_banner_opacity=public_profile_number(user, "public_profile_banner_opacity"),
        public_profile_banner_depth=public_profile_number(user, "public_profile_banner_depth"),
        public_profile_card_radius=public_profile_number(user, "public_profile_card_radius"),
        public_profile_content_width=public_profile_number(user, "public_profile_content_width"),
        public_profile_section_gap=public_profile_number(user, "public_profile_section_gap"),
        public_profile_avatar_shape=getattr(user, "public_profile_avatar_shape", PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE) or PUBLIC_PROFILE_DEFAULT_AVATAR_SHAPE,
        public_profile_animation_style=getattr(user, "public_profile_animation_style", PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE) or PUBLIC_PROFILE_DEFAULT_ANIMATION_STYLE,
        public_profile_section_order=sanitize_public_section_order(getattr(user, "public_profile_section_order", PUBLIC_PROFILE_DEFAULT_SECTION_ORDER)),
        public_profile_section_layout=sanitize_public_section_layout(getattr(user, "public_profile_section_layout", PUBLIC_PROFILE_DEFAULT_SECTION_LAYOUT)),
        public_profile_show_avatar=bool(user.public_profile_show_avatar),
        public_profile_show_banner=bool(user.public_profile_show_banner),
        public_profile_show_bio=bool(user.public_profile_show_bio),
        public_profile_show_stats=bool(user.public_profile_show_stats),
        public_profile_show_score=public_profile_score_flag(user, "public_profile_show_score"),
        public_profile_show_outcomes=public_profile_score_flag(user, "public_profile_show_outcomes"),
        public_profile_show_totals=public_profile_score_flag(user, "public_profile_show_totals"),
        public_profile_show_topics=bool(user.public_profile_show_topics),
        public_profile_show_recent=bool(user.public_profile_show_recent),
        public_profile_recent_attempts_limit=public_profile_recent_limit(user),
        public_profile_show_weekly=bool(user.public_profile_show_weekly),
        public_profile_show_email=bool(user.public_profile_show_email),
        public_profile_show_role=bool(user.public_profile_show_role),
        tests_done=tests_done,
        passed_tests=passed_tests,
        failed_tests=failed_tests,
        disqualified_tests=disqualified_tests,
        abandoned_tests=abandoned_tests,
        success_rate_percent=success_rate,
        average_score_percent=metrics["average_score_percent"],
        best_score_percent=metrics["best_score_percent"],
        topic_stats=metrics["topic_stats"],
        recent_results=metrics["recent_results"],
        weekly_activity=metrics["weekly_activity"],
        awards=[serialize_award(award) for award in awards],
    )


@app.get("/profile/awards", response_model=list[AwardOut])
def profile_awards(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    awards = db.scalars(
        select(Award).where(Award.user_id == current_user.id).order_by(Award.issued_at.desc(), Award.id.desc())
    ).all()
    return [serialize_award(award) for award in awards]


@app.patch("/profile/award-visibility", response_model=UserOut)
def profile_award_visibility(
    payload: dict[str, bool],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    visible = bool(payload.get("show_public_awards", False))
    apply_public_award_visibility(db, current_user, visible)
    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user)


@app.get("/awards/{award_id}/certificate.pdf")
def award_certificate_pdf(
    award_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    award = db.get(Award, award_id)
    if award is None:
        raise HTTPException(status_code=404, detail="Award not found.")
    if award.user_id != current_user.id:
        can_view_award = False
        if award.test_config_id:
            can_view_award = can_view_award or has_access(db, current_user, "assessment.view_results", AccessScopeType.ASSESSMENT, award.test_config_id)
        if award.course_id:
            can_view_award = can_view_award or has_access(db, current_user, "course.view_results", AccessScopeType.COURSE, award.course_id)
        if not can_view_award:
            raise HTTPException(status_code=403, detail="You do not have permission to download this certificate.")
    if award.award_type != AwardType.CERTIFICATE.value:
        raise HTTPException(status_code=400, detail="Only certificate awards can be downloaded as PDF.")
    user = db.get(User, award.user_id)
    attempt = db.get(Attempt, award.attempt_id)
    version = db.get(TestVersion, award.test_version_id) if award.test_version_id else None
    course = db.get(Course, award.course_id) if award.course_id else None
    score_line = f"Score: <strong>{attempt.score if attempt else 0}/{question_max_score(attempt) if attempt else 1}</strong>" if attempt else "Course completed successfully."
    meta_line = (
        f"Version {(version.version_number if version else '-')} | Attempt #{award.attempt_id}"
        if attempt
        else f"Course #{course.id if course else '-'}"
    )
    try:
        from weasyprint import HTML
    except Exception as error:
        raise HTTPException(status_code=503, detail="WeasyPrint is not installed or available.") from error
    html = f"""
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            @page {{ size: letter landscape; margin: 36pt; }}
            body {{ font-family: Arial, sans-serif; color: #111827; }}
            .certificate {{ border: 4px solid #0f766e; height: 480pt; padding: 44pt; }}
            h1 {{ font-size: 34pt; margin: 0 0 26pt; }}
            h2 {{ font-size: 26pt; margin: 0 0 18pt; color: #0f766e; }}
            p {{ font-size: 15pt; line-height: 1.5; }}
            .meta {{ margin-top: 34pt; font-size: 12pt; color: #4b5563; }}
        </style>
    </head>
    <body>
        <section class="certificate">
            <h1>Certificate of Completion</h1>
            <p>This certifies that</p>
            <h2>{(user.username if user else 'User')}</h2>
            <p>completed <strong>{award.title.replace('Certificate: ', '')}</strong>.</p>
            <p>{score_line}</p>
            <p class="meta">Issued {award.issued_at.strftime('%Y-%m-%d')} | {meta_line}</p>
        </section>
    </body>
    </html>
    """
    pdf_bytes = HTML(string=html).write_pdf()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="certificate_{award_id}.pdf"'},
    )
