import base64
import os

from fastapi.testclient import TestClient

from env_loader import load_dotenv

load_dotenv()
database_url = os.getenv("TEST_DATABASE_URL")
if not database_url:
    raise RuntimeError("Set TEST_DATABASE_URL to a disposable PostgreSQL database before running tests. Refusing to use DATABASE_URL.")
if database_url == os.getenv("DATABASE_URL"):
    raise RuntimeError("TEST_DATABASE_URL must not point at the application DATABASE_URL.")
if database_url.startswith("sqlite"):
    raise RuntimeError("SQLite test databases are disabled. Use Docker PostgreSQL.")
os.environ["DATABASE_URL"] = database_url
os.environ.setdefault("JWT_SECRET", "test-secret")

import platform_api


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def login(client: TestClient, username: str, password: str) -> str:
    response = client.post("/auth/login", data={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def reset_platform_database() -> None:
    with platform_api.engine.begin() as connection:
        connection.execute(platform_api.text("DROP SCHEMA public CASCADE"))
        connection.execute(platform_api.text("CREATE SCHEMA public"))
    platform_api.initialize_database()


def test_published_attempt_review_and_question_analytics():
    reset_platform_database()
    client = TestClient(platform_api.app)

    response = client.post(
        "/auth/bootstrap-super-admin",
        json={"username": "admin", "email": "admin@example.com", "password": "ChangeMe123!"},
    )
    assert response.status_code == 200, response.text
    admin_token = login(client, "admin", "ChangeMe123!")

    user_response = client.post(
        "/admin/users",
        headers=auth_headers(admin_token),
        json={
            "username": "candidate",
            "email": "candidate@example.com",
            "password": "ChangeMe123!",
            "role": "user",
            "credits": 2,
        },
    )
    assert user_response.status_code == 200, user_response.text

    config_response = client.post(
        "/admin/test-configs",
        headers=auth_headers(admin_token),
        json={
            "topic_name": "Fleet",
            "level_name": "Route Readiness",
            "duration_seconds": 900,
            "passing_percent": 80,
            "questions_per_attempt": 0,
            "shuffle_options": False,
            "max_cheat_violations": 3,
            "status": "draft",
            "certificate_enabled": True,
            "badge_enabled": True,
            "badge_threshold_percent": 80,
        },
    )
    assert config_response.status_code == 200, config_response.text
    config_id = config_response.json()["id"]

    sections = client.get("/admin/test-sections", headers=auth_headers(admin_token), params={"test_config_id": config_id}).json()
    section_id = sections[0]["id"]
    question_response = client.post(
        "/admin/questions",
        headers=auth_headers(admin_token),
        json={
            "test_config_id": config_id,
            "section_id": section_id,
            "question_text": "What confirms route readiness?",
            "question_type": "one_answer",
            "points": 1,
            "options": ["Stops and timing", "Dashboard color", "Lunch order"],
            "correct_indices": [0],
            "accepted_answers": [],
        },
    )
    assert question_response.status_code == 200, question_response.text
    question_id = question_response.json()["id"]

    publish_response = client.post(f"/admin/test-configs/{config_id}/publish", headers=auth_headers(admin_token))
    assert publish_response.status_code == 200, publish_response.text

    user_token = login(client, "candidate", "ChangeMe123!")
    dashboard_response = client.get("/social/dashboard", headers=auth_headers(user_token))
    assert dashboard_response.status_code == 200, dashboard_response.text
    assert "assignments" in dashboard_response.json()

    start_response = client.post(f"/tests/start/{config_id}", headers=auth_headers(user_token))
    assert start_response.status_code == 200, start_response.text
    start_payload = start_response.json()
    assert start_payload["sections"][0]["title"] == "Main Section"

    submit_response = client.post(
        f"/tests/submit/{start_payload['attempt_id']}",
        headers=auth_headers(user_token),
        json={"answers": {str(question_id): 0}, "time_spent_seconds": {str(question_id): 12}},
    )
    assert submit_response.status_code == 200, submit_response.text
    assert submit_response.json()["passed"] is True

    review_response = client.get(
        f"/attempts/{start_payload['attempt_id']}/review",
        headers=auth_headers(user_token),
    )
    assert review_response.status_code == 200, review_response.text
    review = review_response.json()
    assert review["summary_only"] is False
    assert review["sections"][0]["score"] == 1
    assert review["answers"][0]["time_spent_seconds"] == 12

    private_profile_response = client.get("/profiles/candidate")
    assert private_profile_response.status_code == 200, private_profile_response.text
    private_profile = private_profile_response.json()
    assert private_profile["profile_public"] is False
    assert private_profile["message"] == "User profile is private."
    assert private_profile["tests_done"] is None

    invalid_settings_response = client.patch(
        "/account/settings",
        headers=auth_headers(user_token),
        json={"profile_picture_url": "javascript:alert(1)"},
    )
    assert invalid_settings_response.status_code == 400

    avatar_upload_response = client.post(
        "/account/profile-picture",
        headers=auth_headers(user_token),
        files={
            "file": (
                "avatar.png",
                base64.b64decode(
                    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
                ),
                "image/png",
            )
        },
    )
    assert avatar_upload_response.status_code == 200, avatar_upload_response.text
    assert avatar_upload_response.json()["profile_picture_url"].startswith("/static/uploads/profile-pictures/")

    settings_response = client.patch(
        "/account/settings",
        headers=auth_headers(user_token),
        json={
            "profile_public": True,
            "show_public_awards": True,
            "profile_picture_url": "https://example.com/avatar.png",
        },
    )
    assert settings_response.status_code == 200, settings_response.text
    assert settings_response.json()["profile_public"] is True

    public_profile_response = client.get("/profiles/candidate")
    assert public_profile_response.status_code == 200, public_profile_response.text
    public_profile = public_profile_response.json()
    assert public_profile["profile_public"] is True
    assert public_profile["profile_picture_url"] == "https://example.com/avatar.png"
    assert public_profile["tests_done"] == 1
    assert len(public_profile["awards"]) == 2

    analytics_response = client.get(
        "/admin/question-analytics",
        headers=auth_headers(admin_token),
        params={"test_config_id": config_id},
    )
    assert analytics_response.status_code == 200, analytics_response.text
    analytics = analytics_response.json()
    assert analytics[0]["attempts"] == 1
    assert analytics[0]["correct_percent"] == 100


def test_course_builder_gated_assessment_completion_and_xp():
    reset_platform_database()
    client = TestClient(platform_api.app)

    response = client.post(
        "/auth/bootstrap-super-admin",
        json={"username": "admin", "email": "admin@example.com", "password": "ChangeMe123!"},
    )
    assert response.status_code == 200, response.text
    admin_token = login(client, "admin", "ChangeMe123!")

    user_response = client.post(
        "/admin/users",
        headers=auth_headers(admin_token),
        json={
            "username": "learner",
            "email": "learner@example.com",
            "password": "ChangeMe123!",
            "role": "user",
            "credits": 0,
        },
    )
    assert user_response.status_code == 200, user_response.text

    config_response = client.post(
        "/admin/test-configs",
        headers=auth_headers(admin_token),
        json={
            "topic_name": "Safety",
            "level_name": "Course Gate",
            "duration_seconds": 900,
            "passing_percent": 80,
            "questions_per_attempt": 0,
            "shuffle_options": False,
            "max_cheat_violations": 3,
            "status": "draft",
            "assessment_visibility": "course_gated",
        },
    )
    assert config_response.status_code == 200, config_response.text
    config_id = config_response.json()["id"]
    section_id = client.get("/admin/test-sections", headers=auth_headers(admin_token), params={"test_config_id": config_id}).json()[0]["id"]
    question_response = client.post(
        "/admin/questions",
        headers=auth_headers(admin_token),
        json={
            "test_config_id": config_id,
            "section_id": section_id,
            "question_text": "Which answer unlocks completion?",
            "question_type": "one_answer",
            "points": 1,
            "options": ["Correct", "Wrong"],
            "correct_indices": [0],
            "accepted_answers": [],
        },
    )
    assert question_response.status_code == 200, question_response.text
    question_id = question_response.json()["id"]
    publish_response = client.post(f"/admin/test-configs/{config_id}/publish", headers=auth_headers(admin_token))
    assert publish_response.status_code == 200, publish_response.text

    course_response = client.post(
        "/admin/courses",
        headers=auth_headers(admin_token),
        json={
            "title": "Safety Foundations",
            "summary": "Required safety learning path.",
            "visibility": "public",
            "xp_reward": 100,
            "completion_badge_enabled": True,
            "strict_media": True,
            "max_media_violations": 3,
        },
    )
    assert course_response.status_code == 200, course_response.text
    course = course_response.json()
    course_id = course["id"]
    course_section_id = course["chapters"][0]["sections"][0]["id"]

    rich_block_response = client.post(
        f"/admin/course-sections/{course_section_id}/blocks",
        headers=auth_headers(admin_token),
        json={
            "title": "Read policy",
            "block_type": "rich_text",
            "required": True,
            "content": {"html": "<p><strong>Read this.</strong><script>alert(1)</script></p>"},
            "xp_reward": 10,
        },
    )
    assert rich_block_response.status_code == 200, rich_block_response.text
    rich_block = rich_block_response.json()["chapters"][0]["sections"][0]["blocks"][0]
    assert "<script>" not in rich_block["content"]["html"]

    assessment_block_response = client.post(
        f"/admin/course-sections/{course_section_id}/blocks",
        headers=auth_headers(admin_token),
        json={
            "title": "Final gate",
            "block_type": "assessment",
            "required": True,
            "test_config_id": config_id,
            "gate_type": "final",
            "xp_reward": 20,
        },
    )
    assert assessment_block_response.status_code == 200, assessment_block_response.text
    assessment_block = assessment_block_response.json()["chapters"][0]["sections"][0]["blocks"][1]

    publish_course_response = client.post(f"/admin/courses/{course_id}/publish", headers=auth_headers(admin_token))
    assert publish_course_response.status_code == 200, publish_course_response.text

    user_token = login(client, "learner", "ChangeMe123!")
    catalog_response = client.get("/courses/catalog", headers=auth_headers(user_token))
    assert catalog_response.status_code == 200, catalog_response.text
    assert [item["id"] for item in catalog_response.json()] == [course_id]

    hidden_assessments_response = client.get("/assessments/catalog", headers=auth_headers(user_token))
    assert hidden_assessments_response.status_code == 200, hidden_assessments_response.text
    assert all(item["id"] != config_id for item in hidden_assessments_response.json())

    direct_start_response = client.post(f"/tests/start/{config_id}", headers=auth_headers(user_token))
    assert direct_start_response.status_code == 403

    course_detail_response = client.get(f"/courses/{course_id}", headers=auth_headers(user_token))
    assert course_detail_response.status_code == 200, course_detail_response.text
    detail = course_detail_response.json()
    assert detail["chapters"][0]["sections"][0]["blocks"][1]["locked"] is True

    progress_response = client.post(
        f"/courses/{course_id}/blocks/{rich_block['id']}/progress",
        headers=auth_headers(user_token),
        json={"progress_percent": 100, "completed": True},
    )
    assert progress_response.status_code == 200, progress_response.text
    assert progress_response.json()["progress"]["percent_complete"] == 50

    start_gate_response = client.post(
        f"/courses/{course_id}/assessment-blocks/{assessment_block['id']}/start",
        headers=auth_headers(user_token),
    )
    assert start_gate_response.status_code == 200, start_gate_response.text
    start_payload = start_gate_response.json()
    assert start_payload["remaining_credits"] == 0

    submit_response = client.post(
        f"/tests/submit/{start_payload['attempt_id']}",
        headers=auth_headers(user_token),
        json={"answers": {str(question_id): 0}, "time_spent_seconds": {str(question_id): 4}},
    )
    assert submit_response.status_code == 200, submit_response.text
    assert submit_response.json()["passed"] is True

    completed_course_response = client.get(f"/courses/{course_id}", headers=auth_headers(user_token))
    assert completed_course_response.status_code == 200, completed_course_response.text
    completed_course = completed_course_response.json()
    assert completed_course["progress"]["status"] == "completed"
    assert completed_course["progress"]["percent_complete"] == 100

    leaderboard_response = client.get("/learning/leaderboard", headers=auth_headers(user_token))
    assert leaderboard_response.status_code == 200, leaderboard_response.text
    leaderboard = leaderboard_response.json()
    assert leaderboard[0]["username"] == "learner"
    assert leaderboard[0]["xp"] >= 130
