import sys
from collections import Counter
from pathlib import Path

from sqlalchemy import delete, func, select


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from platform_api import (
    Question,
    QuestionType,
    SessionLocal,
    TestConfig,
    TestSection,
    build_question_payload,
    initialize_database,
    validate_question_definition,
)


TARGET_TOPIC = "Fleet"
TARGET_LEVEL_PREFIX = "Test 1:"
TARGET_LEVEL_NAME = "Test 1: Vehicle Inspection"


SECTIONS = [
    {
        "title": "Pre-Trip Inspection",
        "draw": 2,
        "questions": [
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "During a pre-trip walkaround, which item should be verified before the vehicle leaves the yard?",
                "options": [
                    "Tire condition, lights, mirrors, leaks, and visible damage",
                    "Only the fuel level",
                    "Only the cargo destination",
                    "The last driver's route notes only",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.MULTIPLE_CHOICE,
                "points": 2,
                "text": "Select all findings that should stop dispatch until reviewed.",
                "options": [
                    "Brake warning indicator stays on",
                    "Fluid leak under the vehicle",
                    "Small amount of dust on the dashboard",
                    "Missing vehicle registration document",
                    "A clean windshield",
                ],
                "correct": [0, 1, 3],
            },
            {
                "type": QuestionType.TRUE_FALSE,
                "points": 1,
                "text": "True or false: A cracked side mirror can be ignored if the route is short.",
                "options": ["True", "False"],
                "correct": [1],
            },
            {
                "type": QuestionType.OPEN_QUESTION,
                "points": 2,
                "text": "Name one critical safety item that must be checked before departure.",
                "accepted": ["brakes", "tires", "lights", "mirrors", "seat belt", "seatbelt"],
            },
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "What is the best action when the inspection checklist cannot be completed?",
                "options": [
                    "Report the blocker and hold the vehicle until cleared",
                    "Leave on time and complete it after the first stop",
                    "Ask another driver to sign it later",
                    "Skip the checklist if the vehicle looks clean",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.MULTIPLE_CHOICE,
                "points": 2,
                "text": "Which documentation should match the assigned vehicle before a route starts?",
                "options": [
                    "Vehicle identifier",
                    "Registration or permit details",
                    "Inspection date",
                    "Driver's personal playlist",
                    "Assigned route sheet",
                ],
                "correct": [0, 1, 2, 4],
            },
        ],
    },
    {
        "title": "Safety Equipment",
        "draw": 2,
        "questions": [
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "Where should required emergency equipment be located?",
                "options": [
                    "In the assigned vehicle, accessible and secured",
                    "At the office only",
                    "In another vehicle on the same route",
                    "Anywhere if it was checked last week",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.MULTIPLE_CHOICE,
                "points": 2,
                "text": "Which items are typical vehicle safety equipment checks?",
                "options": [
                    "Fire extinguisher condition",
                    "First aid kit presence",
                    "Warning triangles or cones",
                    "Personal lunch container",
                    "Spare phone charger only",
                ],
                "correct": [0, 1, 2],
            },
            {
                "type": QuestionType.TRUE_FALSE,
                "points": 1,
                "text": "True or false: Emergency equipment should be accessible without unloading cargo.",
                "options": ["True", "False"],
                "correct": [0],
            },
            {
                "type": QuestionType.OPEN_QUESTION,
                "points": 2,
                "text": "If a required safety item is missing, what should the driver do before departure?",
                "accepted": ["report it", "notify supervisor", "replace it", "hold vehicle", "do not depart"],
            },
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "Why should loose equipment be secured before driving?",
                "options": [
                    "It can shift, damage cargo, or injure people during sudden stops",
                    "It improves the radio signal",
                    "It reduces the need for fuel receipts",
                    "It changes the assigned route automatically",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.TRUE_FALSE,
                "points": 1,
                "text": "True or false: A discharged fire extinguisher can remain in service until the next scheduled maintenance date.",
                "options": ["True", "False"],
                "correct": [1],
            },
        ],
    },
    {
        "title": "Route Readiness",
        "draw": 2,
        "questions": [
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "What should be confirmed before accepting a route assignment?",
                "options": [
                    "Stops, timing, vehicle assignment, and route constraints",
                    "Only the first stop address",
                    "Only the expected lunch break",
                    "The previous day's weather report",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.MULTIPLE_CHOICE,
                "points": 2,
                "text": "Which conditions should be escalated before departure?",
                "options": [
                    "Route requires equipment not loaded",
                    "Delivery window conflicts with current start time",
                    "Vehicle assigned does not match route requirements",
                    "Driver prefers a different music station",
                    "Known road closure affects the route",
                ],
                "correct": [0, 1, 2, 4],
            },
            {
                "type": QuestionType.TRUE_FALSE,
                "points": 1,
                "text": "True or false: A route plan should be reviewed before departure even when the driver has completed it before.",
                "options": ["True", "False"],
                "correct": [0],
            },
            {
                "type": QuestionType.OPEN_QUESTION,
                "points": 2,
                "text": "Name one route detail that should be checked before leaving the yard.",
                "accepted": ["stops", "delivery windows", "vehicle assignment", "road closures", "route constraints"],
            },
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "A route has a restricted-height area. What should the driver verify?",
                "options": [
                    "Vehicle height clearance against the restriction",
                    "Only the route number",
                    "Only the fuel card balance",
                    "The tire brand",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.MULTIPLE_CHOICE,
                "points": 2,
                "text": "What information helps dispatch resolve readiness issues quickly?",
                "options": [
                    "Vehicle ID",
                    "Route ID or stop affected",
                    "Specific blocker or missing item",
                    "Time the issue was discovered",
                    "A vague message saying everything is bad",
                ],
                "correct": [0, 1, 2, 3],
            },
        ],
    },
    {
        "title": "Damage and Incident Reporting",
        "draw": 2,
        "questions": [
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "When should new vehicle damage be reported?",
                "options": [
                    "Immediately after it is found",
                    "At the end of the month",
                    "Only if another driver asks",
                    "After the next scheduled inspection",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.MULTIPLE_CHOICE,
                "points": 2,
                "text": "Which details belong in an incident report?",
                "options": [
                    "Date and time",
                    "Location",
                    "Vehicle ID",
                    "Photos or description of damage",
                    "Guess about who will be blamed",
                ],
                "correct": [0, 1, 2, 3],
            },
            {
                "type": QuestionType.TRUE_FALSE,
                "points": 1,
                "text": "True or false: Incident details should be factual and recorded as soon as practical.",
                "options": ["True", "False"],
                "correct": [0],
            },
            {
                "type": QuestionType.OPEN_QUESTION,
                "points": 2,
                "text": "Name one piece of information that should be included when reporting vehicle damage.",
                "accepted": ["vehicle id", "location", "time", "date", "photo", "description", "damage"],
            },
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "What should a driver do after a minor collision if there is any safety concern?",
                "options": [
                    "Stop, secure the area if possible, notify the proper contact, and follow procedure",
                    "Continue the route and report it later if time remains",
                    "Ask a customer to inspect the vehicle",
                    "Delete the route note",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.TRUE_FALSE,
                "points": 1,
                "text": "True or false: Photos can support a damage report when company policy allows them.",
                "options": ["True", "False"],
                "correct": [0],
            },
        ],
    },
    {
        "title": "Maintenance and Fuel",
        "draw": 2,
        "questions": [
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "What should be done when a maintenance warning appears during a route?",
                "options": [
                    "Follow reporting procedure and get direction before continuing if safety is affected",
                    "Ignore it until the next driver takes the vehicle",
                    "Reset the warning without reporting it",
                    "Cover the indicator so it is less distracting",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.MULTIPLE_CHOICE,
                "points": 2,
                "text": "Which records help reconcile vehicle usage after a route?",
                "options": [
                    "Start mileage",
                    "End mileage",
                    "Fuel purchase or card record",
                    "Route or vehicle ID",
                    "Driver's preferred parking spot",
                ],
                "correct": [0, 1, 2, 3],
            },
            {
                "type": QuestionType.TRUE_FALSE,
                "points": 1,
                "text": "True or false: Fuel and mileage records should be accurate enough for audit and maintenance review.",
                "options": ["True", "False"],
                "correct": [0],
            },
            {
                "type": QuestionType.OPEN_QUESTION,
                "points": 2,
                "text": "Name one record that should be captured after fueling a fleet vehicle.",
                "accepted": ["mileage", "odometer", "fuel amount", "receipt", "vehicle id", "fuel card"],
            },
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "Why should recurring vehicle defects be documented?",
                "options": [
                    "They help maintenance identify patterns and prevent failures",
                    "They reduce the need to inspect the vehicle",
                    "They let drivers skip fuel records",
                    "They automatically close the route",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.MULTIPLE_CHOICE,
                "points": 2,
                "text": "Which details are useful when reporting a maintenance issue?",
                "options": [
                    "Vehicle ID",
                    "Warning message or symptom",
                    "When the issue started",
                    "Whether the vehicle is safe to operate",
                    "Unrelated coworker schedule",
                ],
                "correct": [0, 1, 2, 3],
            },
        ],
    },
]


def prepare_question(section: TestSection, spec: dict) -> Question:
    question_type = spec["type"]
    options = spec.get("options", [])
    correct = spec.get("correct", [])
    accepted = spec.get("accepted", [])
    clean_options, clean_correct, clean_accepted = validate_question_definition(
        question_type,
        options,
        correct,
        accepted,
    )
    return Question(
        section=section,
        question_text=str(spec["text"]),
        question_type=question_type.value,
        points=int(spec.get("points", 1)),
        options_json=build_question_payload(clean_options, clean_correct, clean_accepted),
        correct_index=clean_correct[0] if clean_correct else 0,
    )


def main() -> None:
    initialize_database()
    db = SessionLocal()
    try:
        config = db.scalars(
            select(TestConfig)
            .where(TestConfig.topic_name == TARGET_TOPIC)
            .where(TestConfig.level_name.ilike(f"{TARGET_LEVEL_PREFIX}%"))
            .order_by(TestConfig.id.asc())
        ).first()

        if config is None:
            config = TestConfig(
                topic_name=TARGET_TOPIC,
                level_name=TARGET_LEVEL_NAME,
                duration_seconds=900,
                passing_percent=80.0,
                questions_per_attempt=10,
                shuffle_options=True,
                max_cheat_violations=3,
                is_active=True,
            )
            db.add(config)
            db.flush()
        else:
            config.level_name = config.level_name or TARGET_LEVEL_NAME
            config.duration_seconds = max(int(config.duration_seconds or 0), 900)
            config.passing_percent = 80.0
            config.questions_per_attempt = 10
            config.shuffle_options = True
            config.max_cheat_violations = max(int(config.max_cheat_violations or 0), 3)
            config.is_active = True

        db.execute(delete(Question).where(Question.test_config_id == config.id))
        db.execute(delete(TestSection).where(TestSection.test_config_id == config.id))
        db.flush()

        for position, section_spec in enumerate(SECTIONS, start=1):
            section = TestSection(
                test_config_id=config.id,
                title=section_spec["title"],
                position=position,
                questions_per_attempt=int(section_spec["draw"]),
                shuffle_questions=True,
            )
            db.add(section)
            db.flush()
            for question_spec in section_spec["questions"]:
                question = prepare_question(section, question_spec)
                question.test_config_id = config.id
                db.add(question)

        db.commit()

        type_counts = Counter(
            question_type
            for question_type, in db.execute(
                select(Question.question_type).where(Question.test_config_id == config.id)
            ).all()
        )
        sections = db.scalars(
            select(TestSection)
            .where(TestSection.test_config_id == config.id)
            .order_by(TestSection.position.asc())
        ).all()

        print(f"seeded config: {config.id} | {config.topic_name} | {config.level_name}")
        print(f"questions_per_attempt: {config.questions_per_attempt}")
        print(f"sections: {len(sections)}")
        for section in sections:
            count = db.scalar(select(func.count(Question.id)).where(Question.section_id == section.id)) or 0
            print(f"- {section.title}: draw {section.questions_per_attempt}, {count} questions")
        print("question types: " + ", ".join(f"{key}={value}" for key, value in sorted(type_counts.items())))
    finally:
        db.close()


if __name__ == "__main__":
    main()
