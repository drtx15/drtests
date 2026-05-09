import datetime as dt
import math
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from platform_api import (
    Attempt,
    AttemptStatus,
    Question,
    QuestionType,
    SessionLocal,
    TestComment,
    TestConfig,
    TestSection,
    User,
    build_question_payload,
    initialize_database,
)


TOPICS = {
    "HR": [
        "Onboarding Basics",
        "Workplace Conduct",
        "Benefits Knowledge",
        "Timekeeping Rules",
        "Confidentiality",
    ],
    "Fleet": [
        "Vehicle Inspection",
        "Route Readiness",
        "Fuel and Mileage",
        "Incident Reporting",
        "Maintenance Basics",
    ],
    "Safety": [
        "PPE Fundamentals",
        "Hazard Recognition",
        "Emergency Response",
        "Safe Lifting",
        "Fire Prevention",
    ],
}

QUESTION_BANK = {
    "HR": [
        ("What should a new employee complete before starting assigned work?", "Required onboarding paperwork"),
        ("What is the best first step when a workplace policy is unclear?", "Ask a supervisor or HR"),
        ("How should private employee information be handled?", "Share it only with authorized people"),
        ("What should employees do when they miss a scheduled shift?", "Notify the proper contact as soon as possible"),
        ("Which behavior supports a respectful workplace?", "Communicating professionally"),
    ],
    "Fleet": [
        ("What should be checked before operating a vehicle?", "Pre-trip inspection items"),
        ("When should vehicle damage be reported?", "Immediately after it is noticed"),
        ("What record should be accurate after a route?", "Mileage and fuel usage"),
        ("What should a driver do if a warning light appears?", "Follow reporting and maintenance procedures"),
        ("Why are route plans reviewed before departure?", "To confirm readiness and reduce avoidable delays"),
    ],
    "Safety": [
        ("When should PPE be used?", "Whenever the task or hazard requires it"),
        ("What is the correct response to an unsafe condition?", "Report it and avoid unnecessary exposure"),
        ("Where should emergency procedures be reviewed?", "Before an incident occurs"),
        ("What is important when lifting heavy items?", "Use proper technique and get help when needed"),
        ("What helps prevent fires in work areas?", "Keeping heat sources and flammables controlled"),
    ],
}

DISTRACTORS = [
    "Wait until the end of the month",
    "Ignore it if work is busy",
    "Ask an unrelated coworker to decide",
    "Document it only if someone complains",
]

ATTEMPT_USERS = ["Aaron", "Nathan", "Tom", "Sam", "Eric"]


def seed_questions(config: TestConfig, topic: str) -> None:
    core_section = TestSection(
        title="Core Knowledge",
        position=1,
        questions_per_attempt=2,
        shuffle_questions=True,
    )
    scenario_section = TestSection(
        title="Scenario Review",
        position=2,
        questions_per_attempt=2,
        shuffle_questions=True,
    )
    config.sections.extend([core_section, scenario_section])
    for index, (question_text, correct_answer) in enumerate(QUESTION_BANK[topic], start=1):
        base_text = f"{config.topic_name} {config.level_name}: {question_text}"
        if index == 2:
            options = [correct_answer, "Follow documented company procedure"] + DISTRACTORS[:2]
            question_type = QuestionType.MULTIPLE_CHOICE
            correct_indices = [0, 1]
            accepted_answers = []
            points = 2
        elif index == 3:
            options = ["True", "False"]
            question_type = QuestionType.TRUE_FALSE
            correct_indices = [0]
            accepted_answers = []
            points = 1
            base_text = f"{config.topic_name} {config.level_name}: True or false: {correct_answer}."
        elif index == 4:
            options = []
            question_type = QuestionType.OPEN_QUESTION
            correct_indices = []
            accepted_answers = [correct_answer]
            points = 2
        else:
            options = [correct_answer] + DISTRACTORS[:3]
            question_type = QuestionType.ONE_ANSWER
            correct_indices = [0]
            accepted_answers = []
            points = 1
        config.questions.append(
            Question(
                section=core_section if index <= 3 else scenario_section,
                question_text=base_text,
                options_json=build_question_payload(options, correct_indices, accepted_answers),
                correct_index=correct_indices[0] if correct_indices else 0,
                question_type=question_type.value,
                points=points,
            )
        )


def main() -> None:
    initialize_database()
    db = SessionLocal()
    try:
        seeded_configs = db.query(TestConfig).filter(TestConfig.topic_name.in_(TOPICS.keys())).all()
        seeded_config_ids = [config.id for config in seeded_configs]
        if seeded_config_ids:
            db.query(TestComment).filter(TestComment.test_config_id.in_(seeded_config_ids)).delete(
                synchronize_session=False
            )
            db.query(Attempt).filter(Attempt.test_config_id.in_(seeded_config_ids)).delete(synchronize_session=False)
            db.query(Question).filter(Question.test_config_id.in_(seeded_config_ids)).delete(synchronize_session=False)
            db.query(TestSection).filter(TestSection.test_config_id.in_(seeded_config_ids)).delete(
                synchronize_session=False
            )
            db.query(TestConfig).filter(TestConfig.id.in_(seeded_config_ids)).delete(synchronize_session=False)
            db.flush()

        users = {user.username: user for user in db.query(User).filter(User.username.in_(ATTEMPT_USERS)).all()}
        missing_users = sorted(set(ATTEMPT_USERS) - set(users))
        if missing_users:
            raise RuntimeError(f"Missing users: {', '.join(missing_users)}. Run scripts/seed_local_users.py first.")

        created_configs: list[TestConfig] = []
        for topic, level_names in TOPICS.items():
            for level_index, level_name in enumerate(level_names, start=1):
                config = TestConfig(
                    topic_name=topic,
                    level_name=f"Test {level_index}: {level_name}",
                    duration_seconds=900,
                    passing_percent=80.0,
                    questions_per_attempt=4,
                    shuffle_options=True,
                    max_cheat_violations=3,
                    is_active=True,
                )
                seed_questions(config, topic)
                db.add(config)
                created_configs.append(config)

        db.flush()

        now = dt.datetime.now(dt.UTC).replace(microsecond=0, tzinfo=None)
        attempt_count = 0
        for config_index, config in enumerate(created_configs):
            attempt_questions = list(config.questions)[: int(config.questions_per_attempt or len(config.questions))]
            max_score = sum(max(int(question.points or 1), 1) for question in attempt_questions)
            passing_score = math.ceil(max_score * config.passing_percent / 100)
            for plan_index, username in enumerate(ATTEMPT_USERS):
                passed = (config_index + plan_index) % 5 in {0, 2, 4}
                score = max_score if passed and (config_index + plan_index) % 2 == 0 else passing_score if passed else passing_score - 1 if plan_index % 2 else passing_score - 2
                started_at = now - dt.timedelta(days=config_index, hours=plan_index + 1)
                ended_at = started_at + dt.timedelta(minutes=12 + plan_index)
                total_questions = len(attempt_questions)
                db.add(
                    Attempt(
                        user_id=users[username].id,
                        test_config_id=config.id,
                        status=AttemptStatus.COMPLETED.value if passed else AttemptStatus.FAILED.value,
                        started_at=started_at,
                        ended_at=ended_at,
                        score=score,
                        total_questions=total_questions,
                        max_score=max_score,
                        passed=passed,
                    )
                )
                attempt_count += 1

        for user in users.values():
            user.credits = max(user.credits, 5)

        db.commit()
        print(f"seeded test configs: {len(created_configs)}")
        print(f"seeded questions: {len(created_configs) * 5}")
        print(f"seeded completed attempts: {attempt_count}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
