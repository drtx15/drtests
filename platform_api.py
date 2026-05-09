import datetime as dt
import hashlib
import json
import os
import secrets
import smtplib
from email.message import EmailMessage
from enum import Enum
from typing import Annotated
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import jwt
from env_loader import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, create_engine, delete, func, inspect, or_, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker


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

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


class Base(DeclarativeBase):
    pass


class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    USER = "user"


class AttemptStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class QuestionType(str, Enum):
    TRUE_FALSE = "true_false"
    MULTIPLE_CHOICE = "multiple_choice"
    ONE_ANSWER = "one_answer"
    OPEN_QUESTION = "open_question"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    role: Mapped[str] = mapped_column(String(20), default=UserRole.USER.value)
    credits: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    attempts: Mapped[list["Attempt"]] = relationship(back_populates="user")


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

    sections: Mapped[list["TestSection"]] = relationship(
        back_populates="test_config",
        cascade="all,delete",
        order_by="TestSection.position",
    )
    questions: Mapped[list["Question"]] = relationship(back_populates="test_config", cascade="all,delete")
    attempts: Mapped[list["Attempt"]] = relationship(back_populates="test_config")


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


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    test_config_id: Mapped[int] = mapped_column(ForeignKey("test_configs.id"))
    section_id: Mapped[int | None] = mapped_column(ForeignKey("test_sections.id"), nullable=True, index=True)
    question_text: Mapped[str] = mapped_column(Text)
    options_json: Mapped[str] = mapped_column(Text)
    correct_index: Mapped[int] = mapped_column(Integer)
    question_type: Mapped[str] = mapped_column(String(30), default=QuestionType.ONE_ANSWER.value)
    points: Mapped[int] = mapped_column(Integer, default=1)

    test_config: Mapped[TestConfig] = relationship(back_populates="questions")
    section: Mapped[TestSection | None] = relationship(back_populates="questions")


class Attempt(Base):
    __tablename__ = "attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    test_config_id: Mapped[int] = mapped_column(ForeignKey("test_configs.id"))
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

    user: Mapped[User] = relationship(back_populates="attempts")
    test_config: Mapped[TestConfig] = relationship(back_populates="attempts")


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
    question_count: int
    section_count: int = 0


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


class SubmitAttemptIn(BaseModel):
    answers: dict[int, int | list[int] | str]


class SubmitAttemptOut(BaseModel):
    attempt_id: int
    passed: bool
    score: int
    total_questions: int
    max_score: int
    success_percent: float
    remaining_credits: int
    disqualified: bool = False


class CheatViolationIn(BaseModel):
    reason: str = Field(default="focus_lost", max_length=120)


class CheatViolationOut(BaseModel):
    attempt_id: int
    violations: int
    max_violations: int
    failed: bool
    result: SubmitAttemptOut | None = None


class ProfileStatsOut(BaseModel):
    user: UserOut
    tests_done: int
    passed_tests: int
    failed_tests: int
    success_rate_percent: float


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
    started_at: dt.datetime
    ended_at: dt.datetime | None
    topic_name: str
    level_name: str


class UserAdminStatsOut(BaseModel):
    user: UserOut
    tests_done: int
    passed_tests: int
    failed_tests: int
    success_rate_percent: float
    attempts: list[AttemptAdminOut]


class UserAdminUpdateIn(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=120)
    email: EmailStr | None = None
    role: UserRole | None = None
    credits: int | None = Field(default=None, ge=0)
    is_active: bool | None = None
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
    success_percent: float
    ended_at: dt.datetime | None


class TestResultHistoryOut(SocialResultOut):
    test_config_id: int


class SocialDashboardOut(BaseModel):
    tests: list[TestConfigOut]
    active_users: list[SocialActiveUserOut]
    recent_results: list[SocialResultOut]
    following_user_ids: list[int]


def serialize_user(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        role=UserRole(user.role),
        credits=user.credits,
        is_active=user.is_active,
    )


def serialize_test_config(config: TestConfig) -> TestConfigOut:
    return TestConfigOut(
        id=config.id,
        topic_name=config.topic_name,
        level_name=config.level_name,
        duration_seconds=config.duration_seconds,
        passing_percent=config.passing_percent,
        questions_per_attempt=int(config.questions_per_attempt or 0),
        shuffle_options=bool(config.shuffle_options),
        max_cheat_violations=max(int(config.max_cheat_violations or MAX_CHEAT_VIOLATIONS), 1),
        is_active=config.is_active,
        question_count=len(config.questions),
        section_count=len(config.sections),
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


def can_manage_target_user(current_user: User, target_user: User) -> bool:
    if current_user.role == UserRole.SUPER_ADMIN.value:
        return True
    if current_user.role == UserRole.ADMIN.value:
        return target_user.role == UserRole.USER.value
    return False


def build_user_admin_stats(db: Session, user: User) -> UserAdminStatsOut:
    attempts = db.scalars(select(Attempt).where(Attempt.user_id == user.id).order_by(Attempt.id.desc())).all()
    finalized_attempts = [item for item in attempts if item.status != AttemptStatus.IN_PROGRESS.value]
    tests_done = len(finalized_attempts)
    passed_tests = len([item for item in finalized_attempts if item.passed])
    failed_tests = tests_done - passed_tests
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
        success_percent = (item.score / max_score * 100) if max_score else 0.0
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


def build_social_dashboard(db: Session, current_user: User) -> SocialDashboardOut:
    tests = db.scalars(
        select(TestConfig)
        .where(TestConfig.is_active.is_(True))
        .order_by(TestConfig.topic_name.asc(), TestConfig.level_name.asc())
    ).all()
    tests_out = [serialize_test_config(item) for item in tests]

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
        success_percent = (attempt.score / total) * 100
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
                passed=attempt.passed,
                disqualified=bool(attempt.disqualified),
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
                    Attempt.passed.is_(True),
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
        active_users=active_users[:30],
        recent_results=recent_results,
        following_user_ids=following_user_ids,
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


def require_roles(*allowed_roles: UserRole):
    allowed_values = {role.value for role in allowed_roles}

    def _check(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        if current_user.role not in allowed_values:
            raise HTTPException(status_code=403, detail="You do not have permission for this action.")
        return current_user

    return _check


app = FastAPI(
    title="Testing Platform API",
    description=(
        "Central API for desktop and web clients. "
        "Includes shared users, admin/super-admin RBAC, credits, test timers, pass-rate rules, and profile stats."
    ),
    version="1.0.0",
)


def ensure_schema_columns() -> None:
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())
    if "test_configs" not in table_names or "questions" not in table_names or "attempts" not in table_names:
        return

    config_columns = {column["name"] for column in inspector.get_columns("test_configs")}
    question_columns = {column["name"] for column in inspector.get_columns("questions")}
    attempt_columns = {column["name"] for column in inspector.get_columns("attempts")}
    with engine.begin() as connection:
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
        if "question_type" not in question_columns:
            connection.execute(
                text("ALTER TABLE questions ADD COLUMN question_type VARCHAR(30) NOT NULL DEFAULT 'one_answer'")
            )
        if "points" not in question_columns:
            connection.execute(text("ALTER TABLE questions ADD COLUMN points INTEGER NOT NULL DEFAULT 1"))
        if "section_id" not in question_columns:
            connection.execute(text("ALTER TABLE questions ADD COLUMN section_id INTEGER"))
        if "max_score" not in attempt_columns:
            connection.execute(text("ALTER TABLE attempts ADD COLUMN max_score INTEGER NOT NULL DEFAULT 0"))
            connection.execute(text("UPDATE attempts SET max_score = total_questions WHERE max_score = 0"))
        if "question_variants_json" not in attempt_columns:
            connection.execute(text("ALTER TABLE attempts ADD COLUMN question_variants_json TEXT NOT NULL DEFAULT '{}'"))
        if "cheat_violations" not in attempt_columns:
            connection.execute(text("ALTER TABLE attempts ADD COLUMN cheat_violations INTEGER NOT NULL DEFAULT 0"))
        if "disqualified" not in attempt_columns:
            connection.execute(text("ALTER TABLE attempts ADD COLUMN disqualified BOOLEAN NOT NULL DEFAULT FALSE"))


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


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_schema_columns()
    ensure_default_test_sections()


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
    db.commit()
    db.refresh(user)
    return serialize_user(user)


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
def auth_me(current_user: Annotated[User, Depends(get_current_user)]):
    return serialize_user(current_user)


@app.get("/admin/users", response_model=list[UserOut])
def admin_list_users(
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    users = db.scalars(select(User).order_by(User.id.asc())).all()
    return [serialize_user(user) for user in users]


@app.get("/admin/users/{user_id}/stats", response_model=UserAdminStatsOut)
def admin_user_stats(
    user_id: int,
    current_user: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if not can_manage_target_user(current_user, user):
        raise HTTPException(status_code=403, detail="You do not have permission to view this user.")
    return build_user_admin_stats(db, user)


@app.post("/admin/users", response_model=UserOut)
def admin_create_user(
    payload: UserCreateIn,
    current_user: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    if payload.role == UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Cannot create another super admin through this endpoint.")
    if current_user.role == UserRole.ADMIN.value and payload.role != UserRole.USER:
        raise HTTPException(status_code=403, detail="Admins can only create regular users.")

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
        role=payload.role.value,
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
    current_user: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if not can_manage_target_user(current_user, user):
        raise HTTPException(status_code=403, detail="You do not have permission to modify this user.")

    if payload.role == UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Cannot assign super admin role.")
    if user.role == UserRole.SUPER_ADMIN.value and payload.role is not None and payload.role.value != user.role:
        raise HTTPException(status_code=403, detail="Super admin role cannot be changed.")
    if current_user.role == UserRole.ADMIN.value and payload.role is not None and payload.role != UserRole.USER:
        raise HTTPException(status_code=403, detail="Admins can only assign user role.")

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
    if payload.role is not None:
        user.role = payload.role.value
    if payload.credits is not None:
        user.credits = payload.credits
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.password is not None and payload.password.strip():
        user.password_hash = hash_password(payload.password)

    db.commit()
    db.refresh(user)
    return serialize_user(user)


@app.patch("/admin/users/{user_id}/credits", response_model=UserOut)
def admin_add_user_credits(
    user_id: int,
    payload: CreditUpdateIn,
    current_user: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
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
    current_user: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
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
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    existing = db.scalar(
        select(TestConfig).where(
            TestConfig.topic_name == payload.topic_name.strip(),
            TestConfig.level_name == payload.level_name.strip(),
        )
    )
    if existing:
        existing.duration_seconds = payload.duration_seconds
        existing.passing_percent = payload.passing_percent
        existing.questions_per_attempt = payload.questions_per_attempt
        existing.shuffle_options = payload.shuffle_options
        existing.max_cheat_violations = payload.max_cheat_violations
        existing.is_active = payload.is_active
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
        is_active=payload.is_active,
    )
    db.add(config)
    db.flush()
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
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    configs = db.scalars(select(TestConfig).order_by(TestConfig.topic_name, TestConfig.level_name)).all()
    return [serialize_test_config(config) for config in configs]


@app.patch("/admin/test-configs/{test_config_id}", response_model=TestConfigOut)
def admin_update_test_config(
    test_config_id: int,
    payload: TestConfigUpdateIn,
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    config = db.get(TestConfig, test_config_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Test config not found.")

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
        config.is_active = payload.is_active

    db.commit()
    db.refresh(config)
    return serialize_test_config(config)


@app.delete("/admin/test-configs/{test_config_id}")
def admin_delete_test_config(
    test_config_id: int,
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    config = db.get(TestConfig, test_config_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Test config not found.")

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
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
    test_config_id: int | None = Query(default=None),
):
    query = select(TestSection).order_by(TestSection.test_config_id.asc(), TestSection.position.asc(), TestSection.id.asc())
    if test_config_id is not None:
        query = query.where(TestSection.test_config_id == test_config_id)
    sections = db.scalars(query).all()
    return [serialize_test_section(section) for section in sections]


@app.post("/admin/test-configs/{test_config_id}/sections", response_model=TestSectionOut)
def admin_create_test_section(
    test_config_id: int,
    payload: TestSectionCreateIn,
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    config = db.get(TestConfig, test_config_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Test config not found.")
    next_position = (db.scalar(select(func.max(TestSection.position)).where(TestSection.test_config_id == test_config_id)) or 0) + 1
    section = TestSection(
        test_config_id=test_config_id,
        title=payload.title.strip(),
        position=payload.position or next_position,
        questions_per_attempt=payload.questions_per_attempt,
        shuffle_questions=payload.shuffle_questions,
    )
    db.add(section)
    db.commit()
    db.refresh(section)
    return serialize_test_section(section)


@app.patch("/admin/test-sections/{section_id}", response_model=TestSectionOut)
def admin_update_test_section(
    section_id: int,
    payload: TestSectionUpdateIn,
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    section = db.get(TestSection, section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found.")
    if payload.title is not None:
        section.title = payload.title.strip()
    if payload.position is not None:
        section.position = payload.position
    if payload.questions_per_attempt is not None:
        section.questions_per_attempt = payload.questions_per_attempt
    if payload.shuffle_questions is not None:
        section.shuffle_questions = payload.shuffle_questions
    db.commit()
    db.refresh(section)
    return serialize_test_section(section)


@app.delete("/admin/test-sections/{section_id}")
def admin_delete_test_section(
    section_id: int,
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    section = db.get(TestSection, section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Section not found.")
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
    db.delete(section)
    db.commit()
    return {"deleted": True, "moved_to_section_id": sibling.id}


@app.post("/admin/questions", response_model=QuestionPublicOut)
def admin_add_question(
    payload: QuestionCreateIn,
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    config = db.get(TestConfig, payload.test_config_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Test config not found.")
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
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
    test_config_id: int | None = Query(default=None),
):
    query = select(Question).order_by(Question.id.desc())
    if test_config_id is not None:
        query = query.where(Question.test_config_id == test_config_id)
    questions = db.scalars(query).all()
    return [serialize_question_admin(item) for item in questions]


@app.patch("/admin/questions/{question_id}", response_model=QuestionAdminOut)
def admin_update_question(
    question_id: int,
    payload: QuestionUpdateIn,
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    question = db.get(Question, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found.")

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

    db.commit()
    db.refresh(question)
    return serialize_question_admin(question)


@app.patch("/admin/questions/batch", response_model=list[QuestionAdminOut])
def admin_batch_update_questions(
    payload: QuestionBatchUpdateIn,
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    question_ids = sorted({int(item) for item in payload.question_ids})
    questions = db.scalars(select(Question).where(Question.id.in_(question_ids))).all()
    if len(questions) != len(question_ids):
        raise HTTPException(status_code=404, detail="One or more questions were not found.")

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
    db.commit()
    for question in questions:
        db.refresh(question)
    return [serialize_question_admin(question) for question in questions]


@app.post("/admin/questions/batch-delete")
def admin_batch_delete_questions(
    payload: QuestionBatchDeleteIn,
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    question_ids = sorted({int(item) for item in payload.question_ids})
    questions = db.scalars(select(Question).where(Question.id.in_(question_ids))).all()
    if len(questions) != len(question_ids):
        raise HTTPException(status_code=404, detail="One or more questions were not found.")
    for question in questions:
        db.delete(question)
    db.commit()
    return {"deleted": len(questions)}


@app.delete("/admin/questions/{question_id}")
def admin_delete_question(
    question_id: int,
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    question = db.get(Question, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found.")
    db.delete(question)
    db.commit()
    return {"deleted": True}


@app.get("/tests/catalog", response_model=list[TestConfigOut])
def user_list_test_catalog(
    _: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    configs = db.scalars(
        select(TestConfig).where(TestConfig.is_active.is_(True)).order_by(TestConfig.topic_name, TestConfig.level_name)
    ).all()
    return [serialize_test_config(config) for config in configs]


@app.post("/tests/start/{test_config_id}", response_model=TestStartOut)
def user_start_test(
    test_config_id: int,
    current_user: Annotated[User, Depends(require_roles(UserRole.USER, UserRole.ADMIN, UserRole.SUPER_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
):
    config = db.get(TestConfig, test_config_id)
    if config is None or not config.is_active:
        raise HTTPException(status_code=404, detail="Test config not found or inactive.")
    if current_user.credits < 1:
        raise HTTPException(status_code=402, detail="Insufficient credits. 1 credit is required per test try.")
    if len(config.questions) == 0:
        raise HTTPException(status_code=400, detail="This test has no questions yet.")

    randomizer = secrets.SystemRandom()
    selected_questions = select_questions_for_attempt(config, randomizer)
    if not selected_questions:
        raise HTTPException(status_code=400, detail="No questions are available for this test.")

    current_user.credits -= 1
    attempt = Attempt(
        user_id=current_user.id,
        test_config_id=config.id,
        status=AttemptStatus.IN_PROGRESS.value,
        total_questions=len(selected_questions),
        max_score=sum(max(int(question.points or 1), 1) for question in selected_questions),
    )
    db.add(attempt)

    questions_out = []
    variant_questions = []
    for question in selected_questions:
        options = parse_options(question.options_json, question.correct_index)
        option_index_map = list(range(len(options)))
        if config.shuffle_options and len(option_index_map) > 1:
            randomizer.shuffle(option_index_map)
        display_options = [options[index] for index in option_index_map]
        variant_questions.append({"id": question.id, "option_index_map": option_index_map})
        questions_out.append(
            QuestionPublicOut(
                id=question.id,
                section_id=question.section_id,
                section_title=question.section.title if question.section else None,
                question_text=question.question_text,
                question_type=parse_question_type(question.question_type),
                points=max(int(question.points or 1), 1),
                options=display_options,
            )
        )
    attempt.question_variants_json = json.dumps({"questions": variant_questions})
    db.commit()
    db.refresh(attempt)
    return TestStartOut(
        attempt_id=attempt.id,
        duration_seconds=config.duration_seconds,
        passing_percent=config.passing_percent,
        remaining_credits=current_user.credits,
        max_cheat_violations=max(int(config.max_cheat_violations or MAX_CHEAT_VIOLATIONS), 1),
        questions=questions_out,
    )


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

    config_questions = list(config.questions)
    if not config_questions:
        raise HTTPException(status_code=400, detail="No questions configured for this test.")
    question_by_id = {question.id: question for question in config_questions}
    variant_rows = parse_attempt_variants(attempt.question_variants_json)
    variant_by_question_id: dict[int, dict] = {}
    question_ids: list[int] = []
    for row in variant_rows:
        try:
            question_id = int(row.get("id"))
        except (AttributeError, TypeError, ValueError):
            continue
        if question_id in question_by_id:
            question_ids.append(question_id)
            variant_by_question_id[question_id] = row
    questions = [question_by_id[question_id] for question_id in question_ids] if question_ids else config_questions

    score = 0
    max_score = 0
    total_questions = len(questions)
    answer_map = payload.answers

    for question in questions:
        question_type = parse_question_type(question.question_type)
        options, correct_indices, accepted_answers = parse_question_details(question.options_json, question.correct_index)
        points = max(int(question.points or 1), 1)
        max_score += points
        selected_raw = answer_map.get(question.id, "" if question_type == QuestionType.OPEN_QUESTION else -1)

        if question_type == QuestionType.OPEN_QUESTION:
            selected_answer = normalize_answer_text(selected_raw) if isinstance(selected_raw, str) else ""
            accepted = {normalize_answer_text(answer) for answer in accepted_answers}
            if selected_answer and selected_answer in accepted:
                score += points
            continue

        if isinstance(selected_raw, list):
            selected_indices = sorted(
                {
                    int(item)
                    for item in selected_raw
                    if isinstance(item, int) and item >= 0
                }
            )
        elif isinstance(selected_raw, int) and selected_raw >= 0:
            selected_indices = [selected_raw]
        else:
            selected_indices = []
        option_map = variant_by_question_id.get(question.id, {}).get("option_index_map")
        if not isinstance(option_map, list) or len(option_map) != len(options):
            option_map = list(range(len(options)))
        selected_original_indices = sorted(
            {
                int(option_map[index])
                for index in selected_indices
                if 0 <= index < len(option_map)
            }
        )
        if selected_original_indices == correct_indices:
            score += points

    max_score = max(max_score, 1)
    success_percent = (score / max_score) * 100
    passed = success_percent >= config.passing_percent
    attempt.score = score
    attempt.total_questions = total_questions
    attempt.max_score = max_score
    attempt.passed = passed
    attempt.status = AttemptStatus.COMPLETED.value if passed else AttemptStatus.FAILED.value
    attempt.ended_at = dt.datetime.utcnow()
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
    )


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
        success_percent = (attempt.score / total) * 100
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
                passed=attempt.passed,
                disqualified=bool(attempt.disqualified),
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
    attempts = db.scalars(select(Attempt).where(Attempt.user_id == current_user.id)).all()
    tests_done = len(attempts)
    passed_tests = len([item for item in attempts if item.passed])
    failed_tests = tests_done - passed_tests
    success_rate = (passed_tests / tests_done * 100) if tests_done else 0.0
    return ProfileStatsOut(
        user=serialize_user(current_user),
        tests_done=tests_done,
        passed_tests=passed_tests,
        failed_tests=failed_tests,
        success_rate_percent=round(success_rate, 2),
    )
