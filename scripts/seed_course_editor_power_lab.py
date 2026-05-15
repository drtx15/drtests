import datetime as dt
import json
import struct
import sys
import zlib
from pathlib import Path

from sqlalchemy import func, select


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from platform_api import (
    AssessmentVisibility,
    Asset,
    Attempt,
    Course,
    CourseBlock,
    CourseBlockIn,
    CourseBlockType,
    CourseChapter,
    CourseGateType,
    CourseProgress,
    CourseSection,
    CourseStatus,
    CourseVisibility,
    LEARNING_ASSET_DIR,
    LEARNING_ASSET_WEB_PREFIX,
    Question,
    QuestionType,
    SessionLocal,
    TestConfig,
    TestConfigStatus,
    TestSection,
    build_question_payload,
    course_readiness,
    initialize_database,
    normalize_course_block_payload,
    publish_test_version,
    unique_course_slug,
    validate_question_definition,
)


COURSE_TITLE = "Course Editor Power Lab"
COURSE_SLUG = "course-editor-power-lab"
ASSESSMENT_TOPIC = "Course Editor Power Lab"
ASSESSMENT_LEVEL = "Final: Editor Capability Gate"


def png_chunk(name: bytes, data: bytes) -> bytes:
    checksum = zlib.crc32(name + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", checksum)


def hex_rgb(value: str) -> tuple[int, int, int]:
    clean = value.strip().lstrip("#")
    return int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16)


def make_showcase_png(width: int, height: int, accent: str) -> bytes:
    accent_rgb = hex_rgb(accent)
    pixels = [[[12, 19, 27] for _ in range(width)] for _ in range(height)]

    for y in range(height):
        for x in range(width):
            shade = int(18 + 26 * (x / max(width - 1, 1)) + 16 * (y / max(height - 1, 1)))
            pixels[y][x] = [shade // 2, min(shade, 58), min(shade + 12, 78)]

    def rect(x1: int, y1: int, x2: int, y2: int, color: tuple[int, int, int], alpha: float = 1.0) -> None:
        x1 = max(0, min(width, x1))
        x2 = max(0, min(width, x2))
        y1 = max(0, min(height, y1))
        y2 = max(0, min(height, y2))
        for yy in range(y1, y2):
            for xx in range(x1, x2):
                base = pixels[yy][xx]
                pixels[yy][xx] = [int(base[i] * (1 - alpha) + color[i] * alpha) for i in range(3)]

    def line(x1: int, y1: int, x2: int, y2: int, color: tuple[int, int, int], thickness: int = 3) -> None:
        steps = max(abs(x2 - x1), abs(y2 - y1), 1)
        for step in range(steps + 1):
            x = int(x1 + (x2 - x1) * step / steps)
            y = int(y1 + (y2 - y1) * step / steps)
            rect(x - thickness, y - thickness, x + thickness + 1, y + thickness + 1, color, 0.9)

    border = (90, 117, 139)
    panel = (22, 32, 43)
    muted = (45, 58, 72)
    good = (126, 211, 156)
    warn = (241, 196, 118)

    rect(46, 42, width - 46, height - 42, panel, 0.88)
    rect(46, 42, width - 46, 48, accent_rgb, 0.95)
    rect(46, height - 48, width - 46, height - 42, accent_rgb, 0.75)
    rect(46, 42, 52, height - 42, border, 0.75)
    rect(width - 52, 42, width - 46, height - 42, border, 0.75)

    card_w = (width - 150) // 3
    for index in range(3):
        left = 72 + index * (card_w + 18)
        rect(left, 82, left + card_w, 188, (18, 27, 36), 0.92)
        rect(left + 18, 106, left + card_w - 18, 116, accent_rgb, 0.95)
        rect(left + 18, 136, left + card_w - 54, 146, muted, 0.95)
        rect(left + 18, 160, left + int(card_w * (0.48 + index * 0.16)), 170, good if index != 1 else warn, 0.95)

    chart_left = 88
    chart_top = 232
    chart_bottom = height - 88
    chart_right = width - 88
    rect(chart_left, chart_top, chart_right, chart_bottom, (13, 20, 28), 0.72)
    for index in range(5):
        y = chart_top + index * ((chart_bottom - chart_top) // 4)
        line(chart_left, y, chart_right, y, (34, 48, 61), 1)
    points = [
        (chart_left + 30, chart_bottom - 40),
        (chart_left + 180, chart_top + 80),
        (chart_left + 330, chart_bottom - 98),
        (chart_left + 500, chart_top + 36),
        (chart_right - 34, chart_top + 120),
    ]
    for first, second in zip(points, points[1:]):
        line(first[0], first[1], second[0], second[1], accent_rgb, 4)
    for x, y in points:
        rect(x - 9, y - 9, x + 10, y + 10, (226, 232, 240), 0.96)
        rect(x - 5, y - 5, x + 6, y + 6, accent_rgb, 0.96)

    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for red, green, blue in row:
            raw.extend((red, green, blue))

    header = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return header + png_chunk(b"IHDR", ihdr) + png_chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + png_chunk(b"IEND", b"")


def ensure_static_asset(
    db,
    *,
    object_key: str,
    filename: str,
    content_type: str,
    content: bytes,
) -> Asset:
    path = Path(LEARNING_ASSET_DIR) / object_key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)

    asset = db.scalar(select(Asset).where(Asset.object_key == object_key))
    if asset is None:
        asset = Asset(object_key=object_key)
        db.add(asset)
    asset.owner_user_id = None
    asset.filename = filename
    asset.content_type = content_type
    asset.size_bytes = len(content)
    asset.storage_backend = "local"
    asset.public_url = f"{LEARNING_ASSET_WEB_PREFIX}{object_key}"
    db.flush()
    return asset


def prepare_assets(db) -> dict[str, Asset]:
    cover = ensure_static_asset(
        db,
        object_key="editor-power-lab/course-editor-power-lab-cover.png",
        filename="course-editor-power-lab-cover.png",
        content_type="image/png",
        content=make_showcase_png(1400, 560, "#2f8566"),
    )
    map_image = ensure_static_asset(
        db,
        object_key="editor-power-lab/editor-capability-map.png",
        filename="editor-capability-map.png",
        content_type="image/png",
        content=make_showcase_png(1200, 640, "#2b7fa3"),
    )
    checklist = ensure_static_asset(
        db,
        object_key="editor-power-lab/course-launch-checklist.txt",
        filename="course-launch-checklist.txt",
        content_type="text/plain",
        content=(
            "Course Editor Power Lab checklist\n"
            "\n"
            "- Reorder chapters, sections, and blocks.\n"
            "- Edit course metadata, XP, certificate, and badge settings.\n"
            "- Replace uploaded image/file assets.\n"
            "- Confirm HTTP and HTTPS external URLs are accepted.\n"
            "- Publish the gated assessment before launch.\n"
            "- Verify readiness, launch, learners, analytics, and export panels.\n"
        ).encode("utf-8"),
    )
    return {"cover": cover, "map": map_image, "checklist": checklist}


def remove_existing_course_if_safe(db) -> str:
    existing = db.scalar(select(Course).where(Course.slug == COURSE_SLUG))
    if existing is None:
        return COURSE_TITLE
    progress_count = db.scalar(select(func.count(CourseProgress.id)).where(CourseProgress.course_id == existing.id)) or 0
    if int(progress_count) > 0:
        return f"{COURSE_TITLE} {dt.datetime.utcnow():%H%M%S}"
    db.delete(existing)
    db.commit()
    return COURSE_TITLE


def reset_existing_assessment_if_safe(db) -> str:
    existing = db.scalar(
        select(TestConfig)
        .where(TestConfig.topic_name == ASSESSMENT_TOPIC)
        .where(TestConfig.level_name == ASSESSMENT_LEVEL)
    )
    if existing is None:
        return ASSESSMENT_LEVEL
    attempt_count = db.scalar(select(func.count(Attempt.id)).where(Attempt.test_config_id == existing.id)) or 0
    if int(attempt_count) > 0:
        return f"{ASSESSMENT_LEVEL} {dt.datetime.utcnow():%H%M%S}"
    existing.published_version_id = None
    db.flush()
    db.delete(existing)
    db.commit()
    return ASSESSMENT_LEVEL


QUESTION_SECTIONS = [
    {
        "title": "Structure and Flow",
        "draw": 2,
        "questions": [
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "Which editor action best proves the course outline is flexible?",
                "options": [
                    "Dragging a block to a different section and saving the new order",
                    "Only changing the course title",
                    "Opening the learner catalog without changes",
                    "Refreshing the page after every edit",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.MULTIPLE_CHOICE,
                "points": 2,
                "text": "Which items should be checked before launching a full course?",
                "options": [
                    "Required blocks contain content",
                    "Media blocks have a source",
                    "Image blocks include alt text",
                    "Assessment blocks point to a published test",
                    "Every optional block is deleted",
                ],
                "correct": [0, 1, 2, 3],
            },
            {
                "type": QuestionType.TRUE_FALSE,
                "points": 1,
                "text": "True or false: A course can be considered editor-ready even when it has no learning blocks.",
                "correct": [1],
            },
        ],
    },
    {
        "title": "Media and Interaction",
        "draw": 2,
        "questions": [
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "What should an image block include for accessibility?",
                "options": ["Alt text", "Only a long filename", "A hidden button", "No source"],
                "correct": [0],
            },
            {
                "type": QuestionType.MULTIPLE_CHOICE,
                "points": 2,
                "text": "Which block types can exercise learner interaction in this seed course?",
                "options": ["Project", "Discussion", "External tool", "Assessment", "Plain divider"],
                "correct": [0, 1, 2, 3],
            },
            {
                "type": QuestionType.OPEN_QUESTION,
                "points": 2,
                "text": "Name one external URL scheme now accepted by the course editor.",
                "accepted": ["http", "https", "http://", "https://"],
            },
        ],
    },
    {
        "title": "Readiness",
        "draw": 2,
        "questions": [
            {
                "type": QuestionType.TRUE_FALSE,
                "points": 1,
                "text": "True or false: A gated assessment must be published before the course can launch publicly.",
                "correct": [0],
            },
            {
                "type": QuestionType.ONE_ANSWER,
                "points": 1,
                "text": "What should a course admin inspect after seeding this course?",
                "options": [
                    "Readiness, launch, learners, analytics, and export panels",
                    "Only browser zoom controls",
                    "Only the login form",
                    "Only the profile cosmetics page",
                ],
                "correct": [0],
            },
            {
                "type": QuestionType.MULTIPLE_CHOICE,
                "points": 2,
                "text": "Which seeded fields should be editable from the course editor?",
                "options": ["XP", "Estimated minutes", "Completion rule", "Rubric", "Block title"],
                "correct": [0, 1, 2, 3, 4],
            },
        ],
    },
]


def create_assessment(db, level_name: str) -> TestConfig:
    config = TestConfig(
        topic_name=ASSESSMENT_TOPIC,
        level_name=level_name,
        duration_seconds=1500,
        passing_percent=82.0,
        questions_per_attempt=6,
        shuffle_options=True,
        max_cheat_violations=4,
        is_active=True,
        status=TestConfigStatus.ACTIVE.value,
        review_show_section_breakdown=True,
        review_show_wrong_answers=True,
        review_show_correct_answers=True,
        review_show_open_answers=True,
        review_show_time_spent=True,
        certificate_enabled=True,
        badge_enabled=True,
        badge_threshold_percent=92.0,
        assessment_visibility=AssessmentVisibility.COURSE_GATED.value,
    )
    db.add(config)
    db.flush()

    for section_position, section_spec in enumerate(QUESTION_SECTIONS, start=1):
        section = TestSection(
            test_config_id=config.id,
            title=section_spec["title"],
            position=section_position,
            questions_per_attempt=section_spec["draw"],
            shuffle_questions=True,
        )
        db.add(section)
        db.flush()
        for question_spec in section_spec["questions"]:
            question_type = question_spec["type"]
            options, correct_indices, accepted_answers = validate_question_definition(
                question_type,
                question_spec.get("options", []),
                question_spec.get("correct", []),
                question_spec.get("accepted", []),
            )
            db.add(
                Question(
                    test_config_id=config.id,
                    section_id=section.id,
                    question_text=question_spec["text"],
                    options_json=build_question_payload(options, correct_indices, accepted_answers),
                    correct_index=correct_indices[0] if correct_indices else 0,
                    question_type=question_type.value,
                    points=question_spec["points"],
                )
            )

    db.flush()
    publish_test_version(db, config)
    db.commit()
    db.refresh(config)
    return config


def add_section(chapter: CourseChapter, title: str, description: str, minutes: int, position: int) -> CourseSection:
    return CourseSection(
        chapter_id=chapter.id,
        title=title,
        description=description,
        estimated_minutes=minutes,
        position=position,
    )


def add_course_block(db, section: CourseSection, position: int, **payload_values) -> CourseBlock:
    payload = CourseBlockIn(section_id=section.id, position=position, **payload_values)
    normalized = normalize_course_block_payload(db, payload)
    block = CourseBlock(
        section_id=section.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        block_type=payload.block_type.value,
        position=payload.position or position,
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
        max_media_violations=payload.max_media_violations,
        xp_reward=payload.xp_reward,
    )
    db.add(block)
    db.flush()
    return block


def create_course(db, *, title: str, assessment: TestConfig, assets: dict[str, Asset]) -> Course:
    slug = COURSE_SLUG if title == COURSE_TITLE else unique_course_slug(db, title)
    if db.scalar(select(Course).where(Course.slug == slug)) is not None:
        slug = unique_course_slug(db, title)

    course = Course(
        title=title,
        slug=slug,
        subtitle="A full-surface QA course for the course builder.",
        summary=(
            "This seeded course is intentionally overbuilt: it includes uploaded assets, external HTTP/HTTPS URLs, "
            "rich text, media, files, project work, discussion, external tool launch, and gated assessment blocks."
        ),
        level="Advanced",
        language="English",
        instructor_name="Editor QA Team",
        estimated_minutes=165,
        skills_json=json.dumps(
            [
                "Course authoring",
                "Content operations",
                "Assessment design",
                "Media QA",
                "Launch readiness",
                "Learner experience",
            ]
        ),
        learning_objectives_json=json.dumps(
            [
                "Reorder chapters, sections, and blocks without losing content.",
                "Edit every major block type from the course builder.",
                "Validate uploaded assets and external URL handling.",
                "Confirm readiness checks before launch.",
                "Inspect assessment gates, rubrics, transcripts, XP, and completion rules.",
            ]
        ),
        status=CourseStatus.DRAFT.value,
        visibility=CourseVisibility.PRIVATE.value,
        cover_url=assets["cover"].public_url,
        xp_reward=650,
        completion_badge_enabled=True,
        certificate_enabled=True,
        badge_enabled=True,
        strict_media=True,
        max_media_violations=5,
    )
    db.add(course)
    db.flush()

    chapters = [
        CourseChapter(
            course_id=course.id,
            title="1. Foundations and Media",
            description="Basic authoring surfaces plus uploaded and external media.",
            estimated_minutes=55,
            learning_objectives_json=json.dumps(["Inspect metadata.", "Swap assets.", "Verify media rules."]),
            position=1,
        ),
        CourseChapter(
            course_id=course.id,
            title="2. Interactive Work",
            description="Learner actions, rubrics, discussion, launch links, and assessment gates.",
            estimated_minutes=65,
            learning_objectives_json=json.dumps(["Configure interactions.", "Review gated assessment behavior."]),
            position=2,
        ),
        CourseChapter(
            course_id=course.id,
            title="3. Launch Readiness",
            description="Reorder stress content and final readiness validation.",
            estimated_minutes=45,
            learning_objectives_json=json.dumps(["Stress drag order.", "Prepare launch checks."]),
            position=3,
        ),
    ]
    db.add_all(chapters)
    db.flush()

    sections = [
        add_section(chapters[0], "Mission Brief", "Rich content and editor formatting smoke test.", 20, 1),
        add_section(chapters[0], "Media Stack", "Uploaded image, uploaded file, external video, and HTTP links.", 35, 2),
        add_section(chapters[1], "Action Blocks", "Project, discussion, and external tool blocks.", 35, 1),
        add_section(chapters[1], "Assessment Gate", "Published course-gated test embedded in the course path.", 30, 2),
        add_section(chapters[2], "Reorder Stress Test", "Several different block types in one section for drag testing.", 25, 1),
        add_section(chapters[2], "Final Launch Checklist", "A ready-to-launch course ending with clear admin checks.", 20, 2),
    ]
    db.add_all(sections)
    db.flush()

    add_course_block(
        db,
        sections[0],
        1,
        title="Editor Surface Overview",
        description="A formatted lesson with headings, lists, a table, and a regular HTTP link.",
        block_type=CourseBlockType.RICH_TEXT,
        required=True,
        estimated_minutes=12,
        xp_reward=25,
        completion_rule="view",
        content={
            "html": (
                "<h2>Course Editor Power Lab</h2>"
                "<p>This block is seeded to test rich-text rendering, sanitization, and saved HTML edits.</p>"
                "<ul><li>Move this block between sections.</li><li>Edit the heading and save.</li>"
                "<li>Confirm the learner preview keeps the structure.</li></ul>"
                "<table><thead><tr><th>Surface</th><th>What to test</th></tr></thead>"
                "<tbody><tr><td>Metadata</td><td>Title, subtitle, level, minutes, XP.</td></tr>"
                "<tr><td>Structure</td><td>Chapters, sections, block order.</td></tr>"
                "<tr><td>Launch</td><td>Readiness, learners, analytics, export.</td></tr></tbody></table>"
                '<p><a href="http://example.com/editor-playbook" target="_blank">HTTP playbook link</a></p>'
            )
        },
    )
    add_course_block(
        db,
        sections[0],
        2,
        title="Capability Map Image",
        description="Uploaded platform image asset with alt text and source label.",
        block_type=CourseBlockType.IMAGE,
        required=True,
        estimated_minutes=8,
        xp_reward=20,
        completion_rule="view",
        asset_id=assets["map"].id,
        alt_text="Abstract dashboard-style capability map with cards, progress bars, and a line chart.",
        source_label="Seeded platform asset",
    )
    add_course_block(
        db,
        sections[1],
        1,
        title="Launch Checklist Download",
        description="Uploaded text asset attached to a file block.",
        block_type=CourseBlockType.FILE,
        required=False,
        estimated_minutes=5,
        xp_reward=10,
        completion_rule="view",
        asset_id=assets["checklist"].id,
        source_label="Seeded platform asset",
    )
    add_course_block(
        db,
        sections[1],
        2,
        title="External Video With Transcript",
        description="External video block using an HTTP URL and a transcript field.",
        block_type=CourseBlockType.VIDEO,
        required=True,
        estimated_minutes=14,
        xp_reward=35,
        completion_rule="watch_threshold",
        completion_threshold_percent=90,
        max_media_violations=4,
        external_url="http://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
        transcript=(
            "Transcript placeholder: confirm the editor can store a long transcript, strict media settings, "
            "watch threshold completion, and violation limits."
        ),
        source_label="Google sample video over HTTP",
    )
    add_course_block(
        db,
        sections[1],
        3,
        title="HTTP Reference Link",
        description="Simple external link block for the validator path.",
        block_type=CourseBlockType.LINK,
        required=False,
        estimated_minutes=3,
        xp_reward=5,
        completion_rule="view",
        external_url="http://example.com/course-editor-reference",
        source_label="Example HTTP reference",
    )
    add_course_block(
        db,
        sections[2],
        1,
        title="External Tool Launch",
        description="Launch-style block for tool integrations and completion rules.",
        block_type=CourseBlockType.EXTERNAL_TOOL,
        required=True,
        estimated_minutes=12,
        xp_reward=35,
        completion_rule="launch",
        external_url="http://example.com/tools/course-editor-lab?mode=qa",
        source_label="Seeded external tool",
    )
    add_course_block(
        db,
        sections[2],
        2,
        title="Discussion Prompt",
        description="Discussion block with saved prompt content.",
        block_type=CourseBlockType.DISCUSSION,
        required=False,
        estimated_minutes=10,
        xp_reward=20,
        completion_rule="participate",
        content={
            "prompt": (
                "<p>Post one thing that feels strong in the course editor and one thing that still feels weak. "
                "Use a concrete block or workflow as evidence.</p>"
            )
        },
    )
    add_course_block(
        db,
        sections[2],
        3,
        title="Project Submission With Rubric",
        description="Project block for instructions, rubric storage, and submit completion.",
        block_type=CourseBlockType.PROJECT,
        required=True,
        estimated_minutes=18,
        xp_reward=60,
        completion_rule="submit",
        content={
            "instructions": (
                "<p>Redesign one section of this seeded course. Submit the before/after intent, the blocks moved, "
                "and the reason the new order is better.</p>"
            ),
            "submission_type": "text",
        },
        rubric={
            "criteria": [
                {"id": 1, "label": "Uses at least three block types", "points": 2},
                {"id": 2, "label": "Explains the learner flow clearly", "points": 2},
                {"id": 3, "label": "Keeps media and assessment requirements intact", "points": 2},
            ]
        },
    )
    add_course_block(
        db,
        sections[3],
        1,
        title="Inline Editor Capability Check",
        description="Published assessment block configured as an inline gate.",
        block_type=CourseBlockType.ASSESSMENT,
        required=True,
        estimated_minutes=18,
        xp_reward=80,
        completion_rule="pass_assessment",
        test_config_id=assessment.id,
        gate_type=CourseGateType.INLINE,
    )
    add_course_block(
        db,
        sections[4],
        1,
        title="Dense Reorder Notes",
        description="A compact rich-text block next to mixed media blocks for drag testing.",
        block_type=CourseBlockType.RICH_TEXT,
        required=True,
        estimated_minutes=7,
        xp_reward=20,
        completion_rule="view",
        content={
            "html": (
                "<h3>Drag stress area</h3>"
                "<p>Move the external image below the file, then move this note into another section.</p>"
                "<ol><li>Drag the block.</li><li>Save order.</li><li>Refresh and confirm persistence.</li></ol>"
            )
        },
    )
    add_course_block(
        db,
        sections[4],
        2,
        title="External HTTPS Image",
        description="External image block using HTTPS so both schemes are represented.",
        block_type=CourseBlockType.IMAGE,
        required=False,
        estimated_minutes=4,
        xp_reward=10,
        completion_rule="view",
        external_url="https://placehold.co/1200x500/png?text=External+Course+Editor+Media",
        alt_text="Placeholder image labeled External Course Editor Media.",
        source_label="placehold.co",
    )
    add_course_block(
        db,
        sections[4],
        3,
        title="External File URL",
        description="File block backed by an HTTP URL instead of an uploaded asset.",
        block_type=CourseBlockType.FILE,
        required=False,
        estimated_minutes=4,
        xp_reward=10,
        completion_rule="view",
        external_url="http://example.com/downloads/course-editor-audit.csv",
        source_label="Example HTTP file",
    )
    add_course_block(
        db,
        sections[5],
        1,
        title="Admin Launch Checklist",
        description="Final rich-text checklist before testing readiness and launch controls.",
        block_type=CourseBlockType.RICH_TEXT,
        required=True,
        estimated_minutes=8,
        xp_reward=25,
        completion_rule="view",
        content={
            "html": (
                "<h2>Before launch</h2>"
                "<p>Use this course to verify the admin builder without creating new content by hand.</p>"
                "<ul><li>Readiness should pass.</li><li>Every block type should be visible.</li>"
                "<li>Drag order should persist.</li><li>Export should include the seeded structure.</li></ul>"
            )
        },
    )
    add_course_block(
        db,
        sections[5],
        2,
        title="Final Capability Gate",
        description="Second assessment block using the same published test as a final gate.",
        block_type=CourseBlockType.ASSESSMENT,
        required=True,
        estimated_minutes=12,
        xp_reward=100,
        completion_rule="pass_assessment",
        test_config_id=assessment.id,
        gate_type=CourseGateType.FINAL,
    )

    course.updated_at = dt.datetime.utcnow()
    db.commit()
    db.refresh(course)
    return course


def main() -> None:
    initialize_database()
    db = SessionLocal()
    try:
        title = remove_existing_course_if_safe(db)
        assessment_level = reset_existing_assessment_if_safe(db)
        assets = prepare_assets(db)
        assessment = create_assessment(db, assessment_level)
        course = create_course(db, title=title, assessment=assessment, assets=assets)
        readiness = course_readiness(db, course)
        block_count = sum(len(section.blocks) for chapter in course.chapters for section in chapter.sections)
        print(f"seeded course: {course.id} | {course.title} | {course.slug}")
        print(f"chapters: {len(course.chapters)}")
        print(f"sections: {sum(len(chapter.sections) for chapter in course.chapters)}")
        print(f"blocks: {block_count}")
        print(f"assessment: {assessment.id} | published_version_id={assessment.published_version_id}")
        print(f"readiness: {'ready' if readiness.ready else 'not ready'}")
        for item in readiness.items:
            print(f"- {item.label}: {'ok' if item.ok else 'missing'} {item.detail}".rstrip())
        print(f"admin app: http://127.0.0.1:8080/")
    finally:
        db.close()


if __name__ == "__main__":
    main()
