import os
from typing import Any

import requests
from env_loader import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field


load_dotenv()


API_BASE_URL = os.getenv("PLATFORM_API_URL", "http://127.0.0.1:8000").rstrip("/")
COOKIE_NAME = "platform_token"

app = FastAPI(title="Testing Platform Web UI (Vue)", version="2.0.0")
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


class ConfigCreateIn(BaseModel):
    topic_name: str
    level_name: str
    duration_minutes: int = Field(ge=1)
    passing_percent: float = Field(gt=0, le=100)
    questions_per_attempt: int = Field(default=0, ge=0, le=500)
    shuffle_options: bool = True
    max_cheat_violations: int = Field(default=3, ge=1, le=20)
    is_active: bool = True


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


class CheatViolationIn(BaseModel):
    reason: str = Field(default="focus_lost", max_length=120)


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
    if me["role"] not in {"admin", "super_admin"}:
        raise HTTPException(status_code=403, detail="Admin access required.")
    return token, me


def render_vue_app(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="vue_index.html",
        context={"api_base_url": API_BASE_URL},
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


@app.get("/test", response_class=HTMLResponse)
def test_page(request: Request):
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
def webapi_test_start(request: Request, test_config_id: int):
    token = require_token(request)
    return api_request(token, "POST", f"/tests/start/{test_config_id}")


@app.post("/webapi/tests/submit/{attempt_id}")
def webapi_test_submit(request: Request, attempt_id: int, payload: SubmitAttemptIn):
    token = require_token(request)
    return api_request(token, "POST", f"/tests/submit/{attempt_id}", json=payload.model_dump())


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
    users = api_request(token, "GET", "/admin/users")
    test_configs = api_request(token, "GET", "/admin/test-configs")
    sections = api_request(token, "GET", "/admin/test-sections")
    try:
        questions = api_request(token, "GET", "/admin/questions")
    except HTTPException:
        questions = []
    return {"users": users, "test_configs": test_configs, "sections": sections, "questions": questions}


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
        },
    )


@app.delete("/webapi/admin/test-configs/{test_config_id}")
def webapi_admin_delete_config(request: Request, test_config_id: int):
    token, _ = require_admin(request)
    return api_request(token, "DELETE", f"/admin/test-configs/{test_config_id}")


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
            "is_active": True,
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
    return {"ok": True, "config": match, "question": question}
