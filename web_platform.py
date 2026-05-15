import os
from typing import Any
from urllib.parse import quote

import requests
from env_loader import load_dotenv
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field


load_dotenv()


API_BASE_URL = os.getenv("PLATFORM_API_URL", "http://127.0.0.1:8000").rstrip("/")
COOKIE_NAME = "platform_token"

app = FastAPI(title="Learning Platform Web UI (Vue)", version="3.0.0")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> FileResponse:
    return FileResponse("static/favicon.svg", media_type="image/svg+xml")


class LoginIn(BaseModel):
    username: str
    password: str


class AdminUserCreateIn(BaseModel):
    username: str = Field(min_length=3)
    email: str
    password: str = Field(min_length=8)
    role: str = "user"
    credits: int = Field(default=0, ge=0)


class AdminUserUpdateIn(BaseModel):
    username: str = Field(min_length=3)
    email: str
    credits: int = Field(ge=0)
    is_active: bool = True
    role: str | None = None
    password: str | None = None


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
    public_profile_recent_attempts_limit: int | None = Field(default=None, ge=1, le=20)
    public_profile_show_weekly: bool | None = None
    public_profile_show_email: bool | None = None
    public_profile_show_role: bool | None = None


class CreditsIn(BaseModel):
    credits_to_add: int = Field(ge=1)


class ConfigUpdateIn(BaseModel):
    topic_name: str
    level_name: str
    duration_minutes: int = Field(ge=1)
    passing_percent: float = Field(gt=0, le=100)
    questions_per_attempt: int = Field(default=0, ge=0, le=500)
    shuffle_options: bool = True
    max_cheat_violations: int = Field(default=3, ge=1, le=20)
    is_active: bool = True
    status: str = "draft"
    review_show_section_breakdown: bool = True
    review_show_wrong_answers: bool = True
    review_show_correct_answers: bool = True
    review_show_open_answers: bool = True
    review_show_time_spent: bool = True
    certificate_enabled: bool = False
    badge_enabled: bool = False
    badge_threshold_percent: float = Field(default=90.0, ge=1, le=100)
    badge_asset: str | None = None
    assessment_visibility: str = "public"


class ConfigCreateIn(BaseModel):
    topic_name: str
    level_name: str
    duration_minutes: int = Field(ge=1)
    passing_percent: float = Field(gt=0, le=100)
    questions_per_attempt: int = Field(default=0, ge=0, le=500)
    shuffle_options: bool = True
    max_cheat_violations: int = Field(default=3, ge=1, le=20)
    is_active: bool = True
    status: str = "draft"
    review_show_section_breakdown: bool = True
    review_show_wrong_answers: bool = True
    review_show_correct_answers: bool = True
    review_show_open_answers: bool = True
    review_show_time_spent: bool = True
    certificate_enabled: bool = False
    badge_enabled: bool = False
    badge_threshold_percent: float = Field(default=90.0, ge=1, le=100)
    badge_asset: str | None = None
    assessment_visibility: str = "public"


class QuestionCreateIn(BaseModel):
    test_config_id: int
    section_id: int | None = None
    question_text: str = Field(min_length=5)
    question_type: str = "one_answer"
    options: list[str] = Field(default_factory=list, max_length=10)
    correct_indices: list[int] = Field(default_factory=list)
    accepted_answers: list[str] = Field(default_factory=list, max_length=10)
    points: int = Field(default=1, ge=1, le=100)


class QuestionUpdateIn(BaseModel):
    section_id: int | None = None
    question_text: str = Field(min_length=5)
    question_type: str = "one_answer"
    options: list[str] = Field(default_factory=list, max_length=10)
    correct_indices: list[int] = Field(default_factory=list)
    accepted_answers: list[str] = Field(default_factory=list, max_length=10)
    points: int = Field(default=1, ge=1, le=100)


class SectionIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    questions_per_attempt: int = Field(default=0, ge=0, le=500)
    shuffle_questions: bool = True
    position: int | None = Field(default=None, ge=1, le=1000)


class QuestionBatchUpdateIn(BaseModel):
    question_ids: list[int] = Field(min_length=1, max_length=500)
    section_id: int | None = None
    points: int | None = Field(default=None, ge=1, le=100)


class QuestionBatchDeleteIn(BaseModel):
    question_ids: list[int] = Field(min_length=1, max_length=500)


class TestBuilderIn(BaseModel):
    topic_name: str
    level_name: str
    duration_minutes: int = Field(ge=1)
    passing_percent: float = Field(gt=0, le=100)
    question_text: str = Field(min_length=5)
    options: list[str] = Field(min_length=2, max_length=10)
    correct_index: int = Field(ge=0)


class SubmitAttemptIn(BaseModel):
    answers: dict[int, int | list[int] | str]
    time_spent_seconds: dict[int, int] = Field(default_factory=dict)


class AbandonAttemptIn(BaseModel):
    reason: str = "learner_abandoned"
    time_spent_seconds: dict[int, int] = Field(default_factory=dict)


class CheatViolationIn(BaseModel):
    reason: str = Field(default="focus_lost", max_length=120)


class AssignmentIn(BaseModel):
    test_config_id: int
    title: str = Field(min_length=1)
    deadline_at: str | None = None
    attempts_allowed: int = Field(default=1, ge=1, le=100)
    required: bool = True
    pass_required: bool = True
    consume_credits: bool = False
    is_active: bool = True
    user_ids: list[int] = Field(default_factory=list)
    group_ids: list[int] = Field(default_factory=list)


class GroupIn(BaseModel):
    name: str = Field(min_length=1)
    description: str = ""
    user_ids: list[int] = Field(default_factory=list)


class CourseIn(BaseModel):
    title: str = Field(min_length=1, max_length=220)
    subtitle: str = Field(default="", max_length=260)
    summary: str = ""
    level: str = Field(default="", max_length=80)
    language: str = Field(default="English", max_length=80)
    instructor_name: str = Field(default="", max_length=160)
    estimated_minutes: int = Field(default=0, ge=0)
    skills: list[str] = Field(default_factory=list)
    learning_objectives: list[str] = Field(default_factory=list)
    visibility: str = "private"
    cover_url: str | None = None
    xp_reward: int = Field(default=100, ge=0)
    completion_badge_enabled: bool = True
    certificate_enabled: bool = False
    badge_enabled: bool = True
    strict_media: bool = True
    max_media_violations: int = Field(default=3, ge=0, le=20)
    status: str | None = None


class CourseChapterIn(BaseModel):
    title: str = Field(min_length=1, max_length=220)
    description: str = ""
    estimated_minutes: int = Field(default=0, ge=0)
    learning_objectives: list[str] = Field(default_factory=list)
    position: int | None = None


class CourseSectionIn(BaseModel):
    chapter_id: int | None = None
    title: str = Field(min_length=1, max_length=220)
    description: str = ""
    estimated_minutes: int = Field(default=0, ge=0)
    position: int | None = None


class CourseBlockIn(BaseModel):
    section_id: int | None = None
    title: str = Field(min_length=1, max_length=220)
    description: str = ""
    block_type: str = "rich_text"
    position: int | None = None
    required: bool = True
    content: dict[str, Any] = Field(default_factory=dict)
    estimated_minutes: int = Field(default=0, ge=0)
    alt_text: str = ""
    transcript: str = ""
    source_label: str = ""
    rubric: dict[str, Any] = Field(default_factory=dict)
    completion_rule: str = "manual"
    asset_id: int | None = None
    external_url: str | None = None
    test_config_id: int | None = None
    gate_type: str = "none"
    completion_threshold_percent: int = Field(default=95, ge=1, le=100)
    max_media_violations: int = Field(default=3, ge=0, le=20)
    xp_reward: int = Field(default=10, ge=0)


class CourseBlockProgressIn(BaseModel):
    progress_percent: float = Field(default=0, ge=0, le=100)
    media_position_seconds: int = Field(default=0, ge=0)
    media_duration_seconds: int = Field(default=0, ge=0)
    response_text: str | None = None
    completed: bool = False
    violation_reason: str | None = None


class LearningAssignmentIn(BaseModel):
    target_type: str = "course"
    course_id: int | None = None
    test_config_id: int | None = None
    title: str = Field(min_length=1)
    deadline_at: str | None = None
    required: bool = True
    pass_required: bool = True
    consume_credits: bool = False
    is_active: bool = True
    user_ids: list[int] = Field(default_factory=list)
    group_ids: list[int] = Field(default_factory=list)


class CourseLaunchIn(BaseModel):
    access_mode: str = "private"
    title: str | None = None
    deadline_at: str | None = None
    user_ids: list[int] = Field(default_factory=list)
    group_ids: list[int] = Field(default_factory=list)


class CourseAuthoringSuggestionIn(BaseModel):
    title: str = ""
    audience: str = ""
    goal: str = ""
    level: str = ""
    duration_minutes: int = Field(default=120, ge=15)
    skills: list[str] = Field(default_factory=list)


def get_token(request: Request) -> str | None:
    return request.cookies.get(COOKIE_NAME)


def require_token(request: Request) -> str:
    token = get_token(request)
    if not token:
        raise HTTPException(status_code=401, detail="Please log in first.")
    return token


def api_request(
    token: str | None,
    method: str,
    path: str,
    *,
    json: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
    auth: bool = True,
):
    headers = {}
    if auth:
        if not token:
            raise HTTPException(status_code=401, detail="Please log in first.")
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.request(
            method=method,
            url=f"{API_BASE_URL}{path}",
            headers=headers,
            json=json,
            data=data,
            timeout=25,
        )
    except requests.RequestException as error:
        raise HTTPException(status_code=503, detail=f"Network error: {error}") from error

    if response.ok:
        if response.text:
            return response.json()
        return {}

    detail = f"{response.status_code} error"
    try:
        detail = response.json().get("detail", detail)
    except Exception:
        if response.text:
            detail = response.text
    raise HTTPException(status_code=response.status_code, detail=detail)


def require_admin(request: Request):
    token = require_token(request)
    me = api_request(token, "GET", "/auth/me")
    if not me.get("can_use_studio"):
        raise HTTPException(status_code=403, detail="Studio access required.")
    return token, me


def render_vue_app(request: Request):
    static_paths = ["static/vue-app.js", "static/vue-style.css", "templates/vue_index.html"]
    static_version = "dev"
    try:
        static_version = str(int(max(os.path.getmtime(path) for path in static_paths)))
    except OSError:
        pass
    return templates.TemplateResponse(
        request=request,
        name="vue_index.html",
        context={"api_base_url": API_BASE_URL, "static_version": static_version},
    )


@app.get("/", response_class=HTMLResponse)
def root(request: Request):
    return render_vue_app(request)


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(request: Request):
    return render_vue_app(request)


@app.get("/profile", response_class=HTMLResponse)
def profile_page(request: Request):
    return render_vue_app(request)


@app.get("/profile/settings", response_class=HTMLResponse)
@app.get("/profile/settings/", response_class=HTMLResponse)
def profile_settings_page(request: Request):
    return render_vue_app(request)


@app.get("/profile/{username}", response_class=HTMLResponse)
def public_profile_page(request: Request, username: str):
    return render_vue_app(request)


@app.get("/test", response_class=HTMLResponse)
def test_page(request: Request):
    return render_vue_app(request)


@app.get("/courses/{course_id}", response_class=HTMLResponse)
def course_page(request: Request, course_id: int):
    return render_vue_app(request)


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    return render_vue_app(request)


@app.post("/webapi/login")
def webapi_login(payload: LoginIn):
    token_data = api_request(
        None,
        "POST",
        "/auth/login",
        data={"username": payload.username.strip(), "password": payload.password},
        auth=False,
    )
    token = token_data["access_token"]
    me = api_request(token, "GET", "/auth/me")

    response = JSONResponse({"ok": True, "me": me})
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 12,
    )
    return response


@app.post("/webapi/logout")
def webapi_logout():
    response = JSONResponse({"ok": True})
    response.delete_cookie(COOKIE_NAME)
    return response


@app.get("/webapi/session")
def webapi_session(request: Request):
    token = get_token(request)
    if not token:
        return {"authenticated": False}
    try:
        me = api_request(token, "GET", "/auth/me")
    except HTTPException:
        response = JSONResponse({"authenticated": False})
        response.delete_cookie(COOKIE_NAME)
        return response
    return {"authenticated": True, "me": me}


@app.get("/webapi/dashboard")
def webapi_dashboard(request: Request):
    token = require_token(request)
    profile = api_request(token, "GET", "/profile/me")
    social = api_request(token, "GET", "/social/dashboard")
    comments = api_request(token, "GET", "/social/comments")

    comments_by_test: dict[int, list[dict[str, Any]]] = {}
    for item in comments:
        test_id = int(item["test_config_id"])
        comments_by_test.setdefault(test_id, []).append(item)

    return {
        "profile": profile,
        "social_dashboard": social,
        "comments_by_test": comments_by_test,
        "web_test_enabled": True,
    }


@app.get("/webapi/profile")
def webapi_profile(request: Request):
    token = require_token(request)
    profile = api_request(token, "GET", "/profile/me")
    social = api_request(token, "GET", "/social/dashboard")
    me = api_request(token, "GET", "/auth/me")
    my_results = [item for item in social.get("recent_results", []) if int(item.get("user_id", 0)) == int(me["id"])]
    return {"profile": profile, "my_results": my_results}


@app.get("/webapi/account/settings")
def webapi_account_settings(request: Request):
    token = require_token(request)
    return api_request(token, "GET", "/account/settings")


@app.patch("/webapi/account/settings")
def webapi_update_account_settings(request: Request, payload: AccountSettingsIn):
    token = require_token(request)
    return api_request(token, "PATCH", "/account/settings", json=payload.model_dump(exclude_unset=True))


@app.post("/webapi/account/profile-picture")
async def webapi_upload_profile_picture(request: Request, file: UploadFile = File(...)):
    token = require_token(request)
    content = await file.read()
    response = requests.post(
        f"{API_BASE_URL}/account/profile-picture",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": (file.filename or "profile-image", content, file.content_type or "application/octet-stream")},
        timeout=30,
    )
    if response.ok:
        return response.json()
    detail = f"{response.status_code} error"
    try:
        detail = response.json().get("detail", detail)
    except Exception:
        if response.text:
            detail = response.text
    raise HTTPException(status_code=response.status_code, detail=detail)


@app.post("/webapi/account/profile-background")
async def webapi_upload_profile_background(request: Request, file: UploadFile = File(...)):
    token = require_token(request)
    content = await file.read()
    response = requests.post(
        f"{API_BASE_URL}/account/profile-background",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": (file.filename or "profile-background", content, file.content_type or "application/octet-stream")},
        timeout=30,
    )
    if response.ok:
        return response.json()
    detail = f"{response.status_code} error"
    try:
        detail = response.json().get("detail", detail)
    except Exception:
        if response.text:
            detail = response.text
    raise HTTPException(status_code=response.status_code, detail=detail)


@app.post("/webapi/account/profile-page-background")
async def webapi_upload_profile_page_background(request: Request, file: UploadFile = File(...)):
    token = require_token(request)
    content = await file.read()
    response = requests.post(
        f"{API_BASE_URL}/account/profile-page-background",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": (file.filename or "profile-page-background", content, file.content_type or "application/octet-stream")},
        timeout=30,
    )
    if response.ok:
        return response.json()
    detail = f"{response.status_code} error"
    try:
        detail = response.json().get("detail", detail)
    except Exception:
        if response.text:
            detail = response.text
    raise HTTPException(status_code=response.status_code, detail=detail)


@app.get("/webapi/public-profile/{username}")
def webapi_public_profile(username: str):
    clean_username = username.strip()
    if not clean_username:
        raise HTTPException(status_code=404, detail="User not found.")
    return api_request(None, "GET", f"/profiles/{quote(clean_username, safe='')}", auth=False)


@app.patch("/webapi/profile/award-visibility")
def webapi_profile_award_visibility(request: Request, payload: dict[str, bool]):
    token = require_token(request)
    return api_request(token, "PATCH", "/profile/award-visibility", json=payload)


@app.get("/webapi/awards/{award_id}/certificate.pdf")
def webapi_award_certificate(request: Request, award_id: int):
    token = require_token(request)
    response = requests.get(
        f"{API_BASE_URL}/awards/{award_id}/certificate.pdf",
        headers={"Authorization": f"Bearer {token}"},
        timeout=60,
    )
    if not response.ok:
        raise HTTPException(status_code=response.status_code, detail=response.text)
    return Response(
        content=response.content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="certificate_{award_id}.pdf"'},
    )


@app.post("/webapi/community/comments/{test_config_id}")
def webapi_comment(request: Request, test_config_id: int, payload: dict[str, Any]):
    token = require_token(request)
    content = str(payload.get("content", "")).strip()
    if not content:
        raise HTTPException(status_code=400, detail="Comment cannot be empty.")
    return api_request(token, "POST", f"/social/tests/{test_config_id}/comments", json={"content": content})


@app.get("/webapi/tests/{test_config_id}/results")
def webapi_test_results(request: Request, test_config_id: int):
    token = require_token(request)
    return api_request(token, "GET", f"/social/tests/{test_config_id}/results")


@app.post("/webapi/tests/start/{test_config_id}")
def webapi_test_start(request: Request, test_config_id: int, assignment_id: int | None = None):
    token = require_token(request)
    suffix = f"?assignment_id={assignment_id}" if assignment_id is not None else ""
    return api_request(token, "POST", f"/tests/start/{test_config_id}{suffix}")


@app.post("/webapi/tests/submit/{attempt_id}")
def webapi_test_submit(request: Request, attempt_id: int, payload: SubmitAttemptIn):
    token = require_token(request)
    return api_request(token, "POST", f"/tests/submit/{attempt_id}", json=payload.model_dump())


@app.post("/webapi/tests/abandon/{attempt_id}")
def webapi_test_abandon(request: Request, attempt_id: int, payload: AbandonAttemptIn):
    token = require_token(request)
    return api_request(token, "POST", f"/tests/abandon/{attempt_id}", json=payload.model_dump())


@app.post("/webapi/tests/violation/{attempt_id}")
def webapi_test_violation(request: Request, attempt_id: int, payload: CheatViolationIn):
    token = require_token(request)
    return api_request(token, "POST", f"/tests/violation/{attempt_id}", json=payload.model_dump())


@app.post("/webapi/community/follow/{target_user_id}")
def webapi_follow(request: Request, target_user_id: int):
    token = require_token(request)
    return api_request(token, "POST", f"/social/follow/{target_user_id}")


@app.delete("/webapi/community/follow/{target_user_id}")
def webapi_unfollow(request: Request, target_user_id: int):
    token = require_token(request)
    return api_request(token, "DELETE", f"/social/follow/{target_user_id}")


@app.get("/webapi/admin/overview")
def webapi_admin_overview(request: Request):
    token, _ = require_admin(request)
    def optional(path: str) -> list[dict[str, Any]]:
        try:
            return api_request(token, "GET", path)
        except HTTPException as error:
            if error.status_code == 403:
                return []
            raise

    users = optional("/admin/users")
    test_configs = optional("/admin/test-configs")
    courses = optional("/admin/courses")
    sections = optional("/admin/test-sections")
    assignments = optional("/admin/assignments")
    learning_assignments = optional("/admin/learning-assignments")
    groups = optional("/admin/groups")
    try:
        questions = api_request(token, "GET", "/admin/questions")
    except HTTPException:
        questions = []
    return {
        "users": users,
        "test_configs": test_configs,
        "courses": courses,
        "sections": sections,
        "questions": questions,
        "assignments": assignments,
        "learning_assignments": learning_assignments,
        "groups": groups,
    }


@app.get("/webapi/admin/question-analytics")
def webapi_admin_question_analytics(request: Request, test_config_id: int | None = None):
    token, _ = require_admin(request)
    suffix = f"?test_config_id={test_config_id}" if test_config_id else ""
    return api_request(token, "GET", f"/admin/question-analytics{suffix}")


@app.get("/webapi/access/grants")
def webapi_access_grants(request: Request, scope_type: str = "site", scope_id: int | None = None):
    token = require_token(request)
    suffix = f"?scope_type={quote(scope_type)}"
    if scope_id is not None:
        suffix += f"&scope_id={scope_id}"
    return api_request(token, "GET", f"/access/grants{suffix}")


@app.get("/webapi/access/users")
def webapi_access_users(request: Request, scope_type: str = "site", scope_id: int | None = None):
    token = require_token(request)
    suffix = f"?scope_type={quote(scope_type)}"
    if scope_id is not None:
        suffix += f"&scope_id={scope_id}"
    return api_request(token, "GET", f"/access/users{suffix}")


@app.post("/webapi/access/grants")
def webapi_create_access_grant(request: Request, payload: dict[str, Any]):
    token = require_token(request)
    return api_request(token, "POST", "/access/grants", json=payload)


@app.delete("/webapi/access/grants/{grant_id}")
def webapi_delete_access_grant(request: Request, grant_id: int):
    token = require_token(request)
    return api_request(token, "DELETE", f"/access/grants/{grant_id}")


@app.get("/webapi/access/requests")
def webapi_access_requests(request: Request):
    token = require_token(request)
    return api_request(token, "GET", "/access/requests")


@app.post("/webapi/access/requests")
def webapi_create_access_request(request: Request, payload: dict[str, Any]):
    token = require_token(request)
    return api_request(token, "POST", "/access/requests", json=payload)


@app.patch("/webapi/access/requests/{request_id}")
def webapi_review_access_request(request: Request, request_id: int, payload: dict[str, Any]):
    token = require_token(request)
    return api_request(token, "PATCH", f"/access/requests/{request_id}", json=payload)


@app.post("/webapi/admin/test-configs/{test_config_id}/publish")
def webapi_admin_publish_config(request: Request, test_config_id: int):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/test-configs/{test_config_id}/publish")


@app.post("/webapi/admin/test-configs/{test_config_id}/submit-approval")
def webapi_admin_submit_config_approval(request: Request, test_config_id: int):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/test-configs/{test_config_id}/submit-approval")


@app.post("/webapi/admin/test-configs/{test_config_id}/approval")
def webapi_admin_review_config_approval(request: Request, test_config_id: int, payload: dict[str, Any]):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/test-configs/{test_config_id}/approval", json=payload)


@app.post("/webapi/admin/test-configs/{test_config_id}/official")
def webapi_admin_mark_config_official(request: Request, test_config_id: int, payload: dict[str, Any]):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/test-configs/{test_config_id}/official", json=payload)


@app.get("/webapi/attempts/{attempt_id}/review")
def webapi_attempt_review(request: Request, attempt_id: int):
    token = require_token(request)
    return api_request(token, "GET", f"/attempts/{attempt_id}/review")


@app.get("/webapi/assignments")
def webapi_my_assignments(request: Request):
    token = require_token(request)
    return api_request(token, "GET", "/assignments/mine")


@app.get("/webapi/courses/catalog")
def webapi_courses_catalog(request: Request):
    token = require_token(request)
    return api_request(token, "GET", "/courses/catalog")


@app.get("/webapi/courses/{course_id}")
def webapi_course_detail(request: Request, course_id: int):
    token = require_token(request)
    return api_request(token, "GET", f"/courses/{course_id}")


@app.post("/webapi/courses/{course_id}/start")
def webapi_course_start(request: Request, course_id: int):
    token = require_token(request)
    return api_request(token, "POST", f"/courses/{course_id}/start")


@app.post("/webapi/courses/{course_id}/enroll")
def webapi_course_enroll(request: Request, course_id: int):
    token = require_token(request)
    return api_request(token, "POST", f"/courses/{course_id}/enroll")


@app.post("/webapi/courses/{course_id}/blocks/{block_id}/progress")
def webapi_course_block_progress(request: Request, course_id: int, block_id: int, payload: CourseBlockProgressIn):
    token = require_token(request)
    return api_request(token, "POST", f"/courses/{course_id}/blocks/{block_id}/progress", json=payload.model_dump())


@app.post("/webapi/courses/{course_id}/assessment-blocks/{block_id}/start")
def webapi_course_assessment_start(request: Request, course_id: int, block_id: int):
    token = require_token(request)
    return api_request(token, "POST", f"/courses/{course_id}/assessment-blocks/{block_id}/start")


@app.get("/webapi/learning/leaderboard")
def webapi_learning_leaderboard(request: Request):
    token = require_token(request)
    return api_request(token, "GET", "/learning/leaderboard")


@app.get("/webapi/admin/users/{user_id}/stats")
def webapi_admin_user_stats(request: Request, user_id: int):
    token, _ = require_admin(request)
    return api_request(token, "GET", f"/admin/users/{user_id}/stats")


@app.post("/webapi/admin/users")
def webapi_admin_create_user(request: Request, payload: AdminUserCreateIn):
    token, _ = require_admin(request)
    return api_request(token, "POST", "/admin/users", json=payload.model_dump())


@app.patch("/webapi/admin/users/{user_id}")
def webapi_admin_update_user(request: Request, user_id: int, payload: AdminUserUpdateIn):
    token, _ = require_admin(request)
    data = payload.model_dump()
    if not data.get("role"):
        data.pop("role", None)
    if not data.get("password"):
        data.pop("password", None)
    return api_request(token, "PATCH", f"/admin/users/{user_id}", json=data)


@app.patch("/webapi/admin/users/{user_id}/credits")
def webapi_admin_add_credits(request: Request, user_id: int, payload: CreditsIn):
    token, _ = require_admin(request)
    return api_request(token, "PATCH", f"/admin/users/{user_id}/credits", json=payload.model_dump())


@app.delete("/webapi/admin/users/{user_id}")
def webapi_admin_delete_user(request: Request, user_id: int):
    token, _ = require_admin(request)
    return api_request(token, "DELETE", f"/admin/users/{user_id}")


@app.post("/webapi/admin/test-configs")
def webapi_admin_create_config(request: Request, payload: ConfigCreateIn):
    token, _ = require_admin(request)
    return api_request(
        token,
        "POST",
        "/admin/test-configs",
        json={
            "topic_name": payload.topic_name.strip(),
            "level_name": payload.level_name.strip(),
            "duration_seconds": payload.duration_minutes * 60,
            "passing_percent": payload.passing_percent,
            "questions_per_attempt": payload.questions_per_attempt,
            "shuffle_options": payload.shuffle_options,
            "max_cheat_violations": payload.max_cheat_violations,
            "is_active": payload.is_active,
            "status": payload.status,
            "review_show_section_breakdown": payload.review_show_section_breakdown,
            "review_show_wrong_answers": payload.review_show_wrong_answers,
            "review_show_correct_answers": payload.review_show_correct_answers,
            "review_show_open_answers": payload.review_show_open_answers,
            "review_show_time_spent": payload.review_show_time_spent,
            "certificate_enabled": payload.certificate_enabled,
            "badge_enabled": payload.badge_enabled,
            "badge_threshold_percent": payload.badge_threshold_percent,
            "badge_asset": payload.badge_asset,
            "assessment_visibility": payload.assessment_visibility,
        },
    )


@app.patch("/webapi/admin/test-configs/{test_config_id}")
def webapi_admin_update_config(request: Request, test_config_id: int, payload: ConfigUpdateIn):
    token, _ = require_admin(request)
    return api_request(
        token,
        "PATCH",
        f"/admin/test-configs/{test_config_id}",
        json={
            "topic_name": payload.topic_name.strip(),
            "level_name": payload.level_name.strip(),
            "duration_seconds": payload.duration_minutes * 60,
            "passing_percent": payload.passing_percent,
            "questions_per_attempt": payload.questions_per_attempt,
            "shuffle_options": payload.shuffle_options,
            "max_cheat_violations": payload.max_cheat_violations,
            "is_active": payload.is_active,
            "status": payload.status,
            "review_show_section_breakdown": payload.review_show_section_breakdown,
            "review_show_wrong_answers": payload.review_show_wrong_answers,
            "review_show_correct_answers": payload.review_show_correct_answers,
            "review_show_open_answers": payload.review_show_open_answers,
            "review_show_time_spent": payload.review_show_time_spent,
            "certificate_enabled": payload.certificate_enabled,
            "badge_enabled": payload.badge_enabled,
            "badge_threshold_percent": payload.badge_threshold_percent,
            "badge_asset": payload.badge_asset,
            "assessment_visibility": payload.assessment_visibility,
        },
    )


@app.delete("/webapi/admin/test-configs/{test_config_id}")
def webapi_admin_delete_config(request: Request, test_config_id: int):
    token, _ = require_admin(request)
    return api_request(token, "DELETE", f"/admin/test-configs/{test_config_id}")


@app.get("/webapi/admin/questions/import-template")
def webapi_admin_question_import_template(request: Request):
    token, _ = require_admin(request)
    response = requests.get(
        f"{API_BASE_URL}/admin/questions/import-template",
        headers={"Authorization": f"Bearer {token}"},
        timeout=25,
    )
    if not response.ok:
        raise HTTPException(status_code=response.status_code, detail=response.text)
    return Response(
        content=response.content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="question_import_template.csv"'},
    )


@app.get("/webapi/admin/questions/export")
def webapi_admin_questions_export(request: Request, test_config_id: int):
    token, _ = require_admin(request)
    response = requests.get(
        f"{API_BASE_URL}/admin/questions/export",
        headers={"Authorization": f"Bearer {token}"},
        params={"test_config_id": test_config_id},
        timeout=25,
    )
    if not response.ok:
        raise HTTPException(status_code=response.status_code, detail=response.text)
    return Response(
        content=response.content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="test_{test_config_id}_questions.csv"'},
    )


@app.post("/webapi/admin/questions/import")
async def webapi_admin_questions_import(
    request: Request,
    test_config_id: int,
    file: UploadFile = File(...),
    dry_run: bool = False,
):
    token, _ = require_admin(request)
    contents = await file.read()
    response = requests.post(
        f"{API_BASE_URL}/admin/questions/import",
        headers={"Authorization": f"Bearer {token}"},
        params={"test_config_id": test_config_id, "dry_run": str(dry_run).lower()},
        files={"file": (file.filename or "questions.csv", contents, file.content_type or "text/csv")},
        timeout=60,
    )
    if response.ok:
        return response.json()
    detail = response.text
    try:
        detail = response.json().get("detail", detail)
    except Exception:
        pass
    raise HTTPException(status_code=response.status_code, detail=detail)


@app.post("/webapi/admin/test-configs/{test_config_id}/sections")
def webapi_admin_create_section(request: Request, test_config_id: int, payload: SectionIn):
    token, _ = require_admin(request)
    return api_request(
        token,
        "POST",
        f"/admin/test-configs/{test_config_id}/sections",
        json={
            "title": payload.title.strip(),
            "questions_per_attempt": payload.questions_per_attempt,
            "shuffle_questions": payload.shuffle_questions,
            "position": payload.position,
        },
    )


@app.patch("/webapi/admin/test-sections/{section_id}")
def webapi_admin_update_section(request: Request, section_id: int, payload: SectionIn):
    token, _ = require_admin(request)
    return api_request(
        token,
        "PATCH",
        f"/admin/test-sections/{section_id}",
        json={
            "title": payload.title.strip(),
            "questions_per_attempt": payload.questions_per_attempt,
            "shuffle_questions": payload.shuffle_questions,
            "position": payload.position,
        },
    )


@app.delete("/webapi/admin/test-sections/{section_id}")
def webapi_admin_delete_section(request: Request, section_id: int):
    token, _ = require_admin(request)
    return api_request(token, "DELETE", f"/admin/test-sections/{section_id}")


@app.post("/webapi/admin/groups")
def webapi_admin_save_group(request: Request, payload: GroupIn):
    token, _ = require_admin(request)
    return api_request(token, "POST", "/admin/groups", json=payload.model_dump())


@app.post("/webapi/admin/assets/upload")
async def webapi_admin_upload_asset(request: Request, file: UploadFile = File(...)):
    token, _ = require_admin(request)
    contents = await file.read()
    try:
        response = requests.post(
            f"{API_BASE_URL}/admin/assets/upload",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": (file.filename or "learning-asset", contents, file.content_type or "application/octet-stream")},
            timeout=120,
        )
    except requests.RequestException as error:
        raise HTTPException(status_code=503, detail=f"Network error: {error}") from error
    if response.ok:
        return response.json()
    try:
        detail = response.json().get("detail", response.text)
    except Exception:
        detail = response.text or "Asset upload failed."
    raise HTTPException(status_code=response.status_code, detail=detail)


@app.get("/webapi/admin/courses")
def webapi_admin_list_courses(request: Request):
    token, _ = require_admin(request)
    return api_request(token, "GET", "/admin/courses")


@app.post("/webapi/admin/courses")
def webapi_admin_create_course(request: Request, payload: CourseIn):
    token, _ = require_admin(request)
    data = payload.model_dump(exclude_none=True)
    data.pop("status", None)
    return api_request(token, "POST", "/admin/courses", json=data)


@app.post("/webapi/admin/courses/authoring-suggestions")
def webapi_admin_course_authoring_suggestions(request: Request, payload: CourseAuthoringSuggestionIn):
    token, _ = require_admin(request)
    return api_request(token, "POST", "/admin/courses/authoring-suggestions", json=payload.model_dump())


@app.patch("/webapi/admin/courses/{course_id}")
def webapi_admin_update_course(request: Request, course_id: int, payload: CourseIn):
    token, _ = require_admin(request)
    return api_request(token, "PATCH", f"/admin/courses/{course_id}", json=payload.model_dump(exclude_none=True))


@app.post("/webapi/admin/courses/{course_id}/publish")
def webapi_admin_publish_course(request: Request, course_id: int):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/courses/{course_id}/publish")


@app.post("/webapi/admin/courses/{course_id}/submit-approval")
def webapi_admin_submit_course_approval(request: Request, course_id: int):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/courses/{course_id}/submit-approval")


@app.post("/webapi/admin/courses/{course_id}/approval")
def webapi_admin_review_course_approval(request: Request, course_id: int, payload: dict[str, Any]):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/courses/{course_id}/approval", json=payload)


@app.post("/webapi/admin/courses/{course_id}/official")
def webapi_admin_mark_course_official(request: Request, course_id: int, payload: dict[str, Any]):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/courses/{course_id}/official", json=payload)


@app.get("/webapi/admin/courses/{course_id}/readiness")
def webapi_admin_course_readiness(request: Request, course_id: int):
    token, _ = require_admin(request)
    return api_request(token, "GET", f"/admin/courses/{course_id}/readiness")


@app.post("/webapi/admin/courses/{course_id}/launch")
def webapi_admin_course_launch(request: Request, course_id: int, payload: CourseLaunchIn):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/courses/{course_id}/launch", json=payload.model_dump())


@app.get("/webapi/admin/courses/{course_id}/learners")
def webapi_admin_course_learners(request: Request, course_id: int):
    token, _ = require_admin(request)
    return api_request(token, "GET", f"/admin/courses/{course_id}/learners")


@app.get("/webapi/admin/courses/{course_id}/analytics")
def webapi_admin_course_analytics(request: Request, course_id: int):
    token, _ = require_admin(request)
    return api_request(token, "GET", f"/admin/courses/{course_id}/analytics")


@app.get("/webapi/admin/courses/{course_id}/activity")
def webapi_admin_course_activity(request: Request, course_id: int):
    token, _ = require_admin(request)
    return api_request(token, "GET", f"/admin/courses/{course_id}/activity")


@app.get("/webapi/admin/courses/{course_id}/export")
def webapi_admin_course_export(request: Request, course_id: int):
    token, _ = require_admin(request)
    response = requests.get(
        f"{API_BASE_URL}/admin/courses/{course_id}/export",
        headers={"Authorization": f"Bearer {token}"},
        timeout=25,
    )
    if not response.ok:
        detail = response.text or f"{response.status_code} error"
        try:
            detail = response.json().get("detail", detail)
        except Exception:
            pass
        raise HTTPException(status_code=response.status_code, detail=detail)
    return Response(
        content=response.content,
        media_type=response.headers.get("content-type", "text/csv"),
        headers={"Content-Disposition": response.headers.get("content-disposition", f'attachment; filename="course_{course_id}_learners.csv"')},
    )


@app.delete("/webapi/admin/courses/{course_id}")
def webapi_admin_delete_course(request: Request, course_id: int):
    token, _ = require_admin(request)
    return api_request(token, "DELETE", f"/admin/courses/{course_id}")


@app.post("/webapi/admin/courses/{course_id}/chapters")
def webapi_admin_create_course_chapter(request: Request, course_id: int, payload: CourseChapterIn):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/courses/{course_id}/chapters", json=payload.model_dump(exclude_none=True))


@app.patch("/webapi/admin/course-chapters/{chapter_id}")
def webapi_admin_update_course_chapter(request: Request, chapter_id: int, payload: CourseChapterIn):
    token, _ = require_admin(request)
    return api_request(token, "PATCH", f"/admin/course-chapters/{chapter_id}", json=payload.model_dump(exclude_none=True))


@app.post("/webapi/admin/course-chapters/{chapter_id}/sections")
def webapi_admin_create_course_section(request: Request, chapter_id: int, payload: CourseSectionIn):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/course-chapters/{chapter_id}/sections", json=payload.model_dump(exclude_none=True))


@app.patch("/webapi/admin/course-sections/{section_id}")
def webapi_admin_update_course_section(request: Request, section_id: int, payload: CourseSectionIn):
    token, _ = require_admin(request)
    return api_request(token, "PATCH", f"/admin/course-sections/{section_id}", json=payload.model_dump(exclude_none=True))


@app.delete("/webapi/admin/course-sections/{section_id}")
def webapi_admin_delete_course_section(request: Request, section_id: int):
    token, _ = require_admin(request)
    return api_request(token, "DELETE", f"/admin/course-sections/{section_id}")


@app.post("/webapi/admin/course-sections/{section_id}/blocks")
def webapi_admin_create_course_block(request: Request, section_id: int, payload: CourseBlockIn):
    token, _ = require_admin(request)
    return api_request(token, "POST", f"/admin/course-sections/{section_id}/blocks", json=payload.model_dump(exclude_none=True))


@app.patch("/webapi/admin/course-blocks/{block_id}")
def webapi_admin_update_course_block(request: Request, block_id: int, payload: CourseBlockIn):
    token, _ = require_admin(request)
    return api_request(token, "PATCH", f"/admin/course-blocks/{block_id}", json=payload.model_dump(exclude_none=True))


@app.delete("/webapi/admin/course-blocks/{block_id}")
def webapi_admin_delete_course_block(request: Request, block_id: int):
    token, _ = require_admin(request)
    return api_request(token, "DELETE", f"/admin/course-blocks/{block_id}")


@app.post("/webapi/admin/learning-assignments")
def webapi_admin_create_learning_assignment(request: Request, payload: LearningAssignmentIn):
    token, _ = require_admin(request)
    return api_request(token, "POST", "/admin/learning-assignments", json=payload.model_dump())


@app.patch("/webapi/admin/learning-assignments/{assignment_id}")
def webapi_admin_update_learning_assignment(request: Request, assignment_id: int, payload: LearningAssignmentIn):
    token, _ = require_admin(request)
    return api_request(token, "PATCH", f"/admin/learning-assignments/{assignment_id}", json=payload.model_dump())


@app.delete("/webapi/admin/learning-assignments/{assignment_id}")
def webapi_admin_delete_learning_assignment(request: Request, assignment_id: int):
    token, _ = require_admin(request)
    return api_request(token, "DELETE", f"/admin/learning-assignments/{assignment_id}")


@app.post("/webapi/admin/assignments")
def webapi_admin_create_assignment(request: Request, payload: AssignmentIn):
    token, _ = require_admin(request)
    return api_request(token, "POST", "/admin/assignments", json=payload.model_dump())


@app.patch("/webapi/admin/assignments/{assignment_id}")
def webapi_admin_update_assignment(request: Request, assignment_id: int, payload: AssignmentIn):
    token, _ = require_admin(request)
    return api_request(token, "PATCH", f"/admin/assignments/{assignment_id}", json=payload.model_dump())


@app.delete("/webapi/admin/assignments/{assignment_id}")
def webapi_admin_delete_assignment(request: Request, assignment_id: int):
    token, _ = require_admin(request)
    return api_request(token, "DELETE", f"/admin/assignments/{assignment_id}")


@app.post("/webapi/admin/questions")
def webapi_admin_create_question(request: Request, payload: QuestionCreateIn):
    token, _ = require_admin(request)
    clean_options = [item.strip() for item in payload.options]
    clean_correct_indices = sorted({int(item) for item in payload.correct_indices})
    clean_accepted_answers = [item.strip() for item in payload.accepted_answers if item.strip()]
    return api_request(
        token,
        "POST",
        "/admin/questions",
        json={
            "test_config_id": payload.test_config_id,
            "section_id": payload.section_id,
            "question_text": payload.question_text.strip(),
            "question_type": payload.question_type,
            "points": payload.points,
            "options": clean_options,
            "correct_indices": clean_correct_indices,
            "accepted_answers": clean_accepted_answers,
        },
    )


@app.patch("/webapi/admin/questions/{question_id}")
def webapi_admin_update_question(request: Request, question_id: int, payload: QuestionUpdateIn):
    token, _ = require_admin(request)
    clean_options = [item.strip() for item in payload.options]
    clean_correct_indices = sorted({int(item) for item in payload.correct_indices})
    clean_accepted_answers = [item.strip() for item in payload.accepted_answers if item.strip()]
    return api_request(
        token,
        "PATCH",
        f"/admin/questions/{question_id}",
        json={
            "section_id": payload.section_id,
            "question_text": payload.question_text.strip(),
            "question_type": payload.question_type,
            "points": payload.points,
            "options": clean_options,
            "correct_indices": clean_correct_indices,
            "accepted_answers": clean_accepted_answers,
        },
    )


@app.delete("/webapi/admin/questions/{question_id}")
def webapi_admin_delete_question(request: Request, question_id: int):
    token, _ = require_admin(request)
    return api_request(token, "DELETE", f"/admin/questions/{question_id}")


@app.patch("/webapi/admin/questions/batch")
def webapi_admin_batch_update_questions(request: Request, payload: QuestionBatchUpdateIn):
    token, _ = require_admin(request)
    return api_request(token, "PATCH", "/admin/questions/batch", json=payload.model_dump())


@app.post("/webapi/admin/questions/batch-delete")
def webapi_admin_batch_delete_questions(request: Request, payload: QuestionBatchDeleteIn):
    token, _ = require_admin(request)
    return api_request(token, "POST", "/admin/questions/batch-delete", json=payload.model_dump())


@app.post("/webapi/admin/test-builder")
def webapi_admin_test_builder(request: Request, payload: TestBuilderIn):
    token, _ = require_admin(request)

    api_request(
        token,
        "POST",
        "/admin/test-configs",
        json={
            "topic_name": payload.topic_name.strip(),
            "level_name": payload.level_name.strip(),
            "duration_seconds": payload.duration_minutes * 60,
            "passing_percent": payload.passing_percent,
            "questions_per_attempt": 0,
            "shuffle_options": True,
            "max_cheat_violations": 3,
            "is_active": False,
            "status": "draft",
        },
    )
    configs = api_request(token, "GET", "/admin/test-configs")
    match = None
    for item in configs:
        if (
            item["topic_name"].strip().lower() == payload.topic_name.strip().lower()
            and item["level_name"].strip().lower() == payload.level_name.strip().lower()
        ):
            match = item
            break
    if match is None:
        raise HTTPException(status_code=500, detail="Unable to locate created test configuration.")

    clean_options = [item.strip() for item in payload.options]
    question = api_request(
        token,
        "POST",
        "/admin/questions",
        json={
            "test_config_id": int(match["id"]),
            "question_text": payload.question_text.strip(),
            "question_type": "one_answer",
            "points": 1,
            "options": clean_options,
            "correct_indices": [payload.correct_index],
            "accepted_answers": [],
        },
    )
    api_request(token, "POST", f"/admin/test-configs/{int(match['id'])}/publish")
    return {"ok": True, "config": match, "question": question}
