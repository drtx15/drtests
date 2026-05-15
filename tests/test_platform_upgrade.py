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


def test_abandoned_attempt_is_counted_separately():
    reset_platform_database()
    client = TestClient(platform_api.app)

    response = client.post(
        "/auth/bootstrap-super-admin",
        json={"username": "admin", "email": "admin@example.com", "password": "ChangeMe123!"},
    )
    assert response.status_code == 200, response.text
    admin_token = login(client, "admin", "ChangeMe123!")

    client.post(
        "/admin/users",
        headers=auth_headers(admin_token),
        json={
            "username": "dropper",
            "email": "dropper@example.com",
            "password": "ChangeMe123!",
            "role": "user",
            "credits": 2,
        },
    )

    config_response = client.post(
        "/admin/test-configs",
        headers=auth_headers(admin_token),
        json={
            "topic_name": "Ops",
            "level_name": "Abandon Flow",
            "duration_seconds": 600,
            "passing_percent": 80,
            "questions_per_attempt": 0,
            "shuffle_options": False,
            "max_cheat_violations": 3,
            "status": "draft",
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
            "question_text": "What is the abandon test covering?",
            "question_type": "one_answer",
            "points": 1,
            "options": ["Outcome accounting", "Nothing"],
            "correct_indices": [0],
            "accepted_answers": [],
        },
    )
    assert question_response.status_code == 200, question_response.text
    assert client.post(f"/admin/test-configs/{config_id}/publish", headers=auth_headers(admin_token)).status_code == 200

    user_token = login(client, "dropper", "ChangeMe123!")
    start_response = client.post(f"/tests/start/{config_id}", headers=auth_headers(user_token))
    assert start_response.status_code == 200, start_response.text
    attempt_id = start_response.json()["attempt_id"]

    abandon_response = client.post(
        f"/tests/abandon/{attempt_id}",
        headers=auth_headers(user_token),
        json={"reason": "learner_abandoned", "time_spent_seconds": {}},
    )
    assert abandon_response.status_code == 200, abandon_response.text
    abandon_payload = abandon_response.json()
    assert abandon_payload["abandoned"] is True
    assert abandon_payload["passed"] is False
    assert abandon_payload["review_available"] is False

    profile_response = client.get("/profile/me", headers=auth_headers(user_token))
    assert profile_response.status_code == 200, profile_response.text
    profile = profile_response.json()
    assert profile["tests_done"] == 1
    assert profile["passed_tests"] == 0
    assert profile["failed_tests"] == 0
    assert profile["disqualified_tests"] == 0
    assert profile["abandoned_tests"] == 1

    settings_response = client.patch(
        "/account/settings",
        headers=auth_headers(user_token),
        json={"profile_public": True},
    )
    assert settings_response.status_code == 200, settings_response.text
    public_profile = client.get("/profiles/dropper").json()
    assert public_profile["abandoned_tests"] == 1
    assert public_profile["recent_results"][0]["abandoned"] is True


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


def test_course_launch_enrollment_metadata_and_completion_awards():
    reset_platform_database()
    client = TestClient(platform_api.app)

    response = client.post(
        "/auth/bootstrap-super-admin",
        json={"username": "admin", "email": "admin@example.com", "password": "ChangeMe123!"},
    )
    assert response.status_code == 200, response.text
    admin_token = login(client, "admin", "ChangeMe123!")

    learner_response = client.post(
        "/admin/users",
        headers=auth_headers(admin_token),
        json={
            "username": "courselearner",
            "email": "courselearner@example.com",
            "password": "ChangeMe123!",
            "role": "user",
            "credits": 0,
        },
    )
    assert learner_response.status_code == 200, learner_response.text
    learner_id = learner_response.json()["id"]

    outsider_response = client.post(
        "/admin/users",
        headers=auth_headers(admin_token),
        json={
            "username": "outsider",
            "email": "outsider@example.com",
            "password": "ChangeMe123!",
            "role": "user",
            "credits": 0,
        },
    )
    assert outsider_response.status_code == 200, outsider_response.text

    course_response = client.post(
        "/admin/courses",
        headers=auth_headers(admin_token),
        json={
            "title": "Customer Care Foundations",
            "subtitle": "Handle support conversations with confidence.",
            "summary": "A guided path for customer care basics.",
            "level": "Beginner",
            "language": "English",
            "instructor_name": "Learning Admin",
            "estimated_minutes": 45,
            "skills": ["Empathy", "Escalation"],
            "learning_objectives": ["Use the service recovery flow"],
            "visibility": "private",
            "xp_reward": 25,
            "certificate_enabled": True,
            "badge_enabled": True,
            "strict_media": True,
            "max_media_violations": 3,
        },
    )
    assert course_response.status_code == 200, course_response.text
    course = course_response.json()
    course_id = course["id"]
    section_id = course["chapters"][0]["sections"][0]["id"]

    image_response = client.post(
        f"/admin/course-sections/{section_id}/blocks",
        headers=auth_headers(admin_token),
        json={
            "title": "Conversation Map",
            "description": "Review the customer conversation flow before taking calls.",
            "block_type": "image",
            "required": True,
            "external_url": "http://example.com/conversation-map.png",
            "estimated_minutes": 5,
            "source_label": "Internal enablement team",
            "completion_rule": "view",
            "xp_reward": 5,
        },
    )
    assert image_response.status_code == 200, image_response.text
    image_block = image_response.json()["chapters"][0]["sections"][0]["blocks"][0]
    assert image_block["description"] == "Review the customer conversation flow before taking calls."
    assert image_block["source_label"] == "Internal enablement team"
    assert image_block["external_url"] == "http://example.com/conversation-map.png"
    assert image_block["strict_media"] is False

    readiness_response = client.get(f"/admin/courses/{course_id}/readiness", headers=auth_headers(admin_token))
    assert readiness_response.status_code == 200, readiness_response.text
    readiness = readiness_response.json()
    assert readiness["ready"] is False
    assert any(item["key"] == "image_alt" and item["ok"] is False for item in readiness["items"])

    fixed_image_response = client.patch(
        f"/admin/course-blocks/{image_block['id']}",
        headers=auth_headers(admin_token),
        json={
            "section_id": section_id,
            "title": image_block["title"],
            "description": image_block["description"],
            "block_type": "image",
            "required": True,
            "external_url": "http://example.com/conversation-map.png",
            "estimated_minutes": 5,
            "alt_text": "A flowchart showing greeting, diagnosis, resolution, and escalation steps.",
            "source_label": "Internal enablement team",
            "completion_rule": "view",
            "xp_reward": 5,
        },
    )
    assert fixed_image_response.status_code == 200, fixed_image_response.text

    project_response = client.post(
        f"/admin/course-sections/{section_id}/blocks",
        headers=auth_headers(admin_token),
        json={
            "title": "Practice Reply",
            "description": "Draft a customer reply using the service recovery flow.",
            "block_type": "project",
            "required": False,
            "content": {"instructions": "<p>Write a concise response to the scenario.</p>", "submission_type": "text"},
            "rubric": {"criteria": [{"id": 1, "label": "Uses the correct escalation language", "points": 1}]},
            "completion_rule": "submit",
            "strict_media": True,
            "max_media_violations": 0,
            "estimated_minutes": 15,
            "xp_reward": 5,
        },
    )
    assert project_response.status_code == 200, project_response.text
    project_block = project_response.json()["chapters"][0]["sections"][0]["blocks"][1]
    assert project_block["block_type"] == "project"
    assert project_block["rubric"]["criteria"][0]["label"] == "Uses the correct escalation language"

    external_tool_response = client.post(
        f"/admin/course-sections/{section_id}/blocks",
        headers=auth_headers(admin_token),
        json={
            "title": "CRM Sandbox",
            "description": "Open the sandbox to inspect the customer history view.",
            "block_type": "external_tool",
            "required": False,
            "external_url": "https://example.com/crm-sandbox",
            "completion_rule": "launch",
            "estimated_minutes": 10,
            "xp_reward": 0,
        },
    )
    assert external_tool_response.status_code == 200, external_tool_response.text

    ready_response = client.get(f"/admin/courses/{course_id}/readiness", headers=auth_headers(admin_token))
    assert ready_response.status_code == 200, ready_response.text
    assert ready_response.json()["ready"] is True

    learner_token = login(client, "courselearner", "ChangeMe123!")
    outsider_token = login(client, "outsider", "ChangeMe123!")
    private_response = client.get(f"/courses/{course_id}", headers=auth_headers(learner_token))
    assert private_response.status_code == 404

    public_launch_response = client.post(
        f"/admin/courses/{course_id}/launch",
        headers=auth_headers(admin_token),
        json={"access_mode": "public"},
    )
    assert public_launch_response.status_code == 200, public_launch_response.text
    assert public_launch_response.json()["status"] == "published"
    assert public_launch_response.json()["visibility"] == "public"

    catalog_response = client.get("/courses/catalog", headers=auth_headers(learner_token))
    assert catalog_response.status_code == 200, catalog_response.text
    assert course_id in [item["id"] for item in catalog_response.json()]

    assigned_launch_response = client.post(
        f"/admin/courses/{course_id}/launch",
        headers=auth_headers(admin_token),
        json={"access_mode": "assignment_only", "title": "Care Foundations Assignment", "user_ids": [learner_id], "group_ids": []},
    )
    assert assigned_launch_response.status_code == 200, assigned_launch_response.text
    assert assigned_launch_response.json()["visibility"] == "assignment_only"

    outsider_detail_response = client.get(f"/courses/{course_id}", headers=auth_headers(outsider_token))
    assert outsider_detail_response.status_code == 404

    detail_response = client.get(f"/courses/{course_id}", headers=auth_headers(learner_token))
    assert detail_response.status_code == 200, detail_response.text
    assert detail_response.json()["progress"]["status"] == "not_started"
    assert detail_response.json()["progress"]["percent_complete"] == 0

    enroll_response = client.post(f"/courses/{course_id}/enroll", headers=auth_headers(learner_token))
    assert enroll_response.status_code == 200, enroll_response.text
    assert enroll_response.json()["progress"]["enrollment_source"] == "assignment"

    ignored_violation_response = client.post(
        f"/courses/{course_id}/blocks/{image_block['id']}/progress",
        headers=auth_headers(learner_token),
        json={"progress_percent": 0, "completed": False, "violation_reason": "window_blur"},
    )
    assert ignored_violation_response.status_code == 200, ignored_violation_response.text
    ignored_violation_blocks = ignored_violation_response.json()["chapters"][0]["sections"][0]["blocks"]
    assert ignored_violation_blocks[0]["progress"]["violations"] == 0

    complete_response = client.post(
        f"/courses/{course_id}/blocks/{image_block['id']}/progress",
        headers=auth_headers(learner_token),
        json={"progress_percent": 100, "completed": True},
    )
    assert complete_response.status_code == 200, complete_response.text
    completed = complete_response.json()
    assert completed["progress"]["status"] == "completed"
    assert completed["progress"]["percent_complete"] == 100

    strict_violation_response = client.post(
        f"/courses/{course_id}/blocks/{project_block['id']}/progress",
        headers=auth_headers(learner_token),
        json={"progress_percent": 0, "completed": False, "violation_reason": "window_blur"},
    )
    assert strict_violation_response.status_code == 200, strict_violation_response.text
    strict_blocks = strict_violation_response.json()["chapters"][0]["sections"][0]["blocks"]
    strict_project = strict_blocks[1]
    assert strict_project["progress"]["status"] == "failed"
    assert strict_project["progress"]["violations"] == 1

    profile_response = client.get("/profile/me", headers=auth_headers(learner_token))
    assert profile_response.status_code == 200, profile_response.text
    awards = profile_response.json()["awards"]
    assert {award["award_type"] for award in awards if award["course_id"] == course_id} == {"certificate", "badge"}

    learners_response = client.get(f"/admin/courses/{course_id}/learners", headers=auth_headers(admin_token))
    assert learners_response.status_code == 200, learners_response.text
    assert learners_response.json()[0]["percent_complete"] == 100

    analytics_response = client.get(f"/admin/courses/{course_id}/analytics", headers=auth_headers(admin_token))
    assert analytics_response.status_code == 200, analytics_response.text
    analytics = analytics_response.json()
    assert analytics["enrolled"] == 1
    assert analytics["completed"] == 1


def test_access_based_content_workflow_scoped_grants_and_labels():
    reset_platform_database()
    client = TestClient(platform_api.app)

    response = client.post(
        "/auth/bootstrap-super-admin",
        json={"username": "admin", "email": "admin@example.com", "password": "ChangeMe123!"},
    )
    assert response.status_code == 200, response.text
    admin_token = login(client, "admin", "ChangeMe123!")

    for username in ("creator", "collaborator", "viewer"):
        user_response = client.post(
            "/admin/users",
            headers=auth_headers(admin_token),
            json={
                "username": username,
                "email": f"{username}@example.com",
                "password": "ChangeMe123!",
                "role": "user",
                "credits": 1,
            },
        )
        assert user_response.status_code == 200, user_response.text

    creator_token = login(client, "creator", "ChangeMe123!")
    collaborator_token = login(client, "collaborator", "ChangeMe123!")
    viewer_token = login(client, "viewer", "ChangeMe123!")

    creator_me = client.get("/auth/me", headers=auth_headers(creator_token))
    assert creator_me.status_code == 200, creator_me.text
    assert creator_me.json()["can_use_studio"] is True
    assert creator_me.json()["can_create_courses"] is True
    assert creator_me.json()["can_create_assessments"] is True

    assessment_response = client.post(
        "/admin/test-configs",
        headers=auth_headers(creator_token),
        json={
            "topic_name": "Creator Ops",
            "level_name": "Draft One",
            "duration_seconds": 600,
            "passing_percent": 70,
            "questions_per_attempt": 0,
            "shuffle_options": False,
            "max_cheat_violations": 3,
            "status": "active",
        },
    )
    assert assessment_response.status_code == 200, assessment_response.text
    assessment = assessment_response.json()
    assessment_id = assessment["id"]
    assert assessment["status"] == "draft"
    assert assessment["is_active"] is False
    assert assessment["content_origin"] == "user_created"
    assert assessment["created_by_username"] == "creator"
    assert assessment["official"] is False

    section_response = client.get(
        "/admin/test-sections",
        headers=auth_headers(creator_token),
        params={"test_config_id": assessment_id},
    )
    assert section_response.status_code == 200, section_response.text
    section_id = section_response.json()[0]["id"]
    question_response = client.post(
        "/admin/questions",
        headers=auth_headers(creator_token),
        json={
            "test_config_id": assessment_id,
            "section_id": section_id,
            "question_text": "What can the creator do?",
            "question_type": "one_answer",
            "points": 1,
            "options": ["Submit for approval", "Self publish"],
            "correct_indices": [0],
            "accepted_answers": [],
        },
    )
    assert question_response.status_code == 200, question_response.text

    denied_publish = client.post(f"/admin/test-configs/{assessment_id}/publish", headers=auth_headers(creator_token))
    assert denied_publish.status_code == 403

    submit_response = client.post(f"/admin/test-configs/{assessment_id}/submit-approval", headers=auth_headers(creator_token))
    assert submit_response.status_code == 200, submit_response.text
    assert submit_response.json()["approval_status"] == "pending_approval"

    creator_grants_response = client.get(
        "/access/grants",
        headers=auth_headers(creator_token),
        params={"scope_type": "assessment", "scope_id": assessment_id},
    )
    assert creator_grants_response.status_code == 200, creator_grants_response.text
    creator_grants = creator_grants_response.json()
    assert any(item["permission"] == "assessment.edit" and item["username"] == "creator" for item in creator_grants)

    collaborator_id = client.get("/auth/me", headers=auth_headers(collaborator_token)).json()["id"]
    eligible_users_response = client.get(
        "/access/users",
        headers=auth_headers(creator_token),
        params={"scope_type": "assessment", "scope_id": assessment_id},
    )
    assert eligible_users_response.status_code == 200, eligible_users_response.text
    assert any(item["id"] == collaborator_id and item["username"] == "collaborator" for item in eligible_users_response.json())

    publish_grant_denied = client.post(
        "/access/grants",
        headers=auth_headers(creator_token),
        json={
            "user_id": collaborator_id,
            "permission": "assessment.publish",
            "scope_type": "assessment",
            "scope_id": assessment_id,
        },
    )
    assert publish_grant_denied.status_code == 403

    edit_grant_response = client.post(
        "/access/grants",
        headers=auth_headers(creator_token),
        json={
            "user_id": collaborator_id,
            "permission": "assessment.edit",
            "scope_type": "assessment",
            "scope_id": assessment_id,
        },
    )
    assert edit_grant_response.status_code == 200, edit_grant_response.text
    assert edit_grant_response.json()["permission"] == "assessment.edit"

    collaborator_edit_response = client.patch(
        f"/admin/test-configs/{assessment_id}",
        headers=auth_headers(collaborator_token),
        json={"passing_percent": 75},
    )
    assert collaborator_edit_response.status_code == 200, collaborator_edit_response.text
    assert collaborator_edit_response.json()["passing_percent"] == 75

    other_assessment_response = client.post(
        "/admin/test-configs",
        headers=auth_headers(creator_token),
        json={
            "topic_name": "Creator Ops",
            "level_name": "Other Draft",
            "duration_seconds": 600,
            "passing_percent": 70,
            "questions_per_attempt": 0,
            "shuffle_options": False,
            "max_cheat_violations": 3,
        },
    )
    assert other_assessment_response.status_code == 200, other_assessment_response.text
    unrelated_edit_response = client.patch(
        f"/admin/test-configs/{other_assessment_response.json()['id']}",
        headers=auth_headers(collaborator_token),
        json={"passing_percent": 85},
    )
    assert unrelated_edit_response.status_code == 403

    self_request_response = client.post(
        "/access/requests",
        headers=auth_headers(creator_token),
        json={
            "permissions": ["assessment.publish"],
            "scope_type": "assessment",
            "scope_id": assessment_id,
            "reason": "Need to publish my assessment.",
        },
    )
    assert self_request_response.status_code == 200, self_request_response.text
    self_review_response = client.patch(
        f"/access/requests/{self_request_response.json()['id']}",
        headers=auth_headers(creator_token),
        json={"approved": True, "decision_note": "Approving myself"},
    )
    assert self_review_response.status_code == 403

    creator_official_response = client.post(
        f"/admin/test-configs/{assessment_id}/official",
        headers=auth_headers(creator_token),
        json={"official": True},
    )
    assert creator_official_response.status_code == 403

    approval_response = client.post(
        f"/admin/test-configs/{assessment_id}/approval",
        headers=auth_headers(admin_token),
        json={"approved": True, "decision_note": "Ready."},
    )
    assert approval_response.status_code == 200, approval_response.text
    approved_assessment = approval_response.json()["test_config"]
    assert approved_assessment["status"] == "active"
    assert approved_assessment["approval_status"] == "published"
    assert approved_assessment["content_origin"] == "user_created"
    assert approved_assessment["created_by_username"] == "creator"
    assert approved_assessment["official"] is False

    public_assessments = client.get("/assessments/catalog", headers=auth_headers(viewer_token))
    assert public_assessments.status_code == 200, public_assessments.text
    public_assessment = next(item for item in public_assessments.json() if item["id"] == assessment_id)
    assert public_assessment["content_origin"] == "user_created"
    assert public_assessment["created_by_username"] == "creator"
    assert public_assessment["official"] is False

    admin_official_response = client.post(
        f"/admin/test-configs/{assessment_id}/official",
        headers=auth_headers(admin_token),
        json={"official": True},
    )
    assert admin_official_response.status_code == 200, admin_official_response.text
    assert admin_official_response.json()["official"] is True
    assert admin_official_response.json()["content_origin"] == "official"

    course_response = client.post(
        "/admin/courses",
        headers=auth_headers(creator_token),
        json={
            "title": "Creator Course",
            "summary": "Approved public summary.",
            "visibility": "public",
            "status": "published",
            "xp_reward": 10,
        },
    )
    assert course_response.status_code == 200, course_response.text
    course = course_response.json()
    course_id = course["id"]
    assert course["visibility"] == "private"
    assert course["status"] == "draft"
    assert course["content_origin"] == "user_created"
    section_id = course["chapters"][0]["sections"][0]["id"]

    block_response = client.post(
        f"/admin/course-sections/{section_id}/blocks",
        headers=auth_headers(creator_token),
        json={
            "title": "Read first",
            "block_type": "rich_text",
            "required": True,
            "content": {"html": "<p>Approved lesson.</p>"},
            "xp_reward": 5,
        },
    )
    assert block_response.status_code == 200, block_response.text

    course_publish_denied = client.post(f"/admin/courses/{course_id}/publish", headers=auth_headers(creator_token))
    assert course_publish_denied.status_code == 403
    course_submit_response = client.post(f"/admin/courses/{course_id}/submit-approval", headers=auth_headers(creator_token))
    assert course_submit_response.status_code == 200, course_submit_response.text
    assert course_submit_response.json()["approval_status"] == "pending_approval"

    course_approval_response = client.post(
        f"/admin/courses/{course_id}/approval",
        headers=auth_headers(admin_token),
        json={"approved": True, "decision_note": "Ready."},
    )
    assert course_approval_response.status_code == 200, course_approval_response.text
    approved_course = course_approval_response.json()
    assert approved_course["status"] == "published"
    assert approved_course["visibility"] == "public"
    assert approved_course["content_origin"] == "user_created"
    assert approved_course["official"] is False

    course_catalog_response = client.get("/courses/catalog", headers=auth_headers(viewer_token))
    assert course_catalog_response.status_code == 200, course_catalog_response.text
    public_course = next(item for item in course_catalog_response.json() if item["id"] == course_id)
    assert public_course["summary"] == "Approved public summary."
    assert public_course["created_by_username"] == "creator"

    draft_update_response = client.patch(
        f"/admin/courses/{course_id}",
        headers=auth_headers(creator_token),
        json={"summary": "Draft summary waiting for approval."},
    )
    assert draft_update_response.status_code == 200, draft_update_response.text
    assert draft_update_response.json()["approval_status"] == "changes_pending"

    live_snapshot_response = client.get(f"/courses/{course_id}", headers=auth_headers(viewer_token))
    assert live_snapshot_response.status_code == 200, live_snapshot_response.text
    assert live_snapshot_response.json()["summary"] == "Approved public summary."
