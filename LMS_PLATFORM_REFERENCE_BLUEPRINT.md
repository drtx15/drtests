# LMS Platform Reference and Refactoring Blueprint

Date: 2026-05-12  
Repository context: `D:\drtx\tester\tester`  
Audience: product owner, engineer, designer, future contributors  
Scope: Canvas, Open edX, Moodle, TalentLMS, Docebo, CYPHER Learning, and the current tester/learning platform in this repository.

This document is a working blueprint, not a clone plan. The goal is to use mature LMS platforms as references, extract the patterns that matter, and turn the current platform into a coherent learning, assessment, administration, and gamification product.

The requested reference split is used throughout:

- Architecture references: Canvas, Open edX, Moodle.
- Product and gamification references: TalentLMS, Docebo, CYPHER.
- Test taker UI references: Canvas, Moodle, Open edX.

## Source Map

Official and primary references checked for this document:

- Canvas LMS source repository: https://github.com/instructure/canvas-lms
- Canvas LMS API documentation: https://developerdocs.instructure.com/services/canvas
- Canvas External Tools / LTI documentation: https://developerdocs.instructure.com/services/canvas/resources/external_tools
- Canvas Data 2 overview: https://community.canvaslms.com/t5/Admin-Guide/What-is-Canvas-Data-2/ta-p/560956
- Canvas Student Guide, taking a quiz: https://community.instructure.com/en/kb/articles/661350-how-do-i-take-a-quiz
- Open edX platform architecture: https://docs.openedx.org/en/latest/developers/references/developer_guide/architecture.html
- Open edX hooks extension framework: https://docs.openedx.org/en/latest/developers/concepts/hooks_extension_framework.html
- Open edX learner problem view: https://docs.openedx.org/en/latest/educators/references/course_development/learner_problem_view.html
- Open edX timed exams: https://docs.openedx.org/en/latest/learners/completing_assignments/timed_exams.html
- Open edX problem types: https://docs.openedx.org/en/latest/educators/references/course_development/exercise_tools/guide_problem_types.html
- Moodle architecture: https://docs.moodle.org/dev/Moodle_architecture
- Moodle plugin types: https://moodledev.io/docs/5.0/apis/plugintypes
- Moodle quiz use: https://docs.moodle.org/502/en/Using_Quiz
- TalentLMS features: https://www.talentlms.com/features
- TalentLMS gamification guide: https://help.talentlms.com/hc/en-us/articles/9651488201628-A-guide-to-the-TalentLMS-gamification-features
- Docebo gamification app: https://help.docebo.com/hc/en-us/articles/360020083520-Activating-and-managing-the-Gamification-app
- Docebo leaderboards: https://help.docebo.com/hc/en-us/articles/360020079660-Creating-and-managing-leaderboards
- CYPHER gamification tour: https://www.cypherlearning.com/tour/gamification

## Current Platform Snapshot

The current repository is already more than a simple tester. It is a small LMS-plus-assessment product with a FastAPI backend, a FastAPI web shell, a Vue single-page frontend, PostgreSQL storage, MinIO/local learning assets, assessment security logic, awards, profile pages, and a course builder.

Important local files:

- `platform_api.py`: main FastAPI backend, SQLAlchemy models, Pydantic schemas, business logic, assessment engine, course logic, profile logic, awards, assets, admin APIs.
- `web_platform.py`: web UI server and backend-for-frontend layer that proxies browser requests to the API and renders the Vue shell.
- `templates/vue_index.html`: main Vue application template.
- `static/vue-app.js`: large client-side application state, computed values, actions, test runner, admin tools, course player, profile analytics.
- `static/vue-style.css`: main design system and layout CSS.
- `migrations/versions/*`: Alembic migrations for platform upgrade, public profiles, courses, learning ecosystem.
- `tests/test_platform_upgrade.py`: integration tests for published attempts, reviews, question analytics, gated courses, XP, and leaderboard behavior.
- `docker-compose.yml`: PostgreSQL, Adminer, MinIO.

Current backend domains already present:

- Users and roles: `super_admin`, `admin`, `user`.
- Test configs: status, visibility, timer, passing percent, random question count, review visibility, certificate/badge settings.
- Test sections: section ordering, per-section draw, question grouping.
- Test versions: published snapshots to protect historical attempts from later edits.
- Questions and question versions: one-answer, multiple-choice, true/false, open question.
- Attempts and attempt answers: score, selected answers, correct answer snapshot, time spent, disqualification.
- Groups and assignments: direct users or groups, attempts allowed, deadlines, required/pass required, credit consumption.
- Awards: badges and certificates, public visibility.
- Social/community: follows and comments.
- Assets: uploaded learning files/images/videos with local or MinIO storage.
- Courses: courses, chapters, sections, blocks, block types, strict media, gates, assessments inside courses.
- Progress: course progress, block progress, media progress, assessment block progress.
- Learning events: XP ledger with unique keys.
- Learning assignments: course or assessment targets.
- Leaderboard: current XP ranking.
- Profiles: private/public profiles, score analytics, trend charts, awards.

Current frontend surfaces already present:

- Login and authenticated app shell.
- Learner dashboard with search, topic filters, public assessments, courses, assignments, recent activity, people/leaderboard.
- Course catalog cards and course player with outline, active block, media, links, assessment gates, completion actions.
- Secure test runner with start screen, timer, section progress, question dots, violation banner, keyboard/visibility handling, submit confirmation, review.
- Profile and public profile pages with score ring, outcomes, skill map, trend charts, weekly activity, awards.
- Admin UI with tabs for tests, courses, users, analytics, assignments.
- Course builder with left catalog, chapter/section/block hierarchy, upload actions, publish.
- Test builder, question CRUD, batch actions, CSV import/export.
- Groups and assignment workflows.

Current strengths:

- The platform already has a real domain model, not just static screens.
- Test versioning is the correct direction. It is one of the most important assessment-system decisions.
- Assessment review visibility is configurable, which is necessary for serious exams.
- Course-gated assessments already exist, so the platform can support learning paths.
- Learning events are modeled as a ledger, which is the correct foundation for XP, badges, rewards, analytics, and auditability.
- The UI has dense operational surfaces: admin can manage users, courses, tests, assignments, and analytics from one product.
- The tests cover important behavior across publish/start/submit/review and course-gate XP.

Current risks:

- `platform_api.py` is too large. It mixes schema, persistence, domain rules, serialization, startup repair code, mail, certificate generation, assets, and endpoints.
- `static/vue-app.js` is too large. State, routing, networking, test runner, admin CRUD, profile analytics, and course player are all in one component.
- The platform currently behaves like a product, but the code is organized like an early prototype. Future feature work will slow down unless domains are separated.
- Admin UI appears dense and functional, but the course builder still feels like a raw database editor in places. It needs authoring flow, preview, and content state clarity.
- Gamification exists as XP/awards/leaderboard, but not yet as a fully designed motivation system with rules, segments, resets, levels, teams, and rewards.
- Analytics are useful but not yet a first-class reporting model with event taxonomy, report definitions, scheduled exports, or business KPIs.
- Secure test mode needs precise language and audit boundaries. Browser focus/visibility detection is useful, but it is not full proctoring.

## Strategic Product Direction

The product should not try to become Canvas, Moodle, Open edX, TalentLMS, Docebo, and CYPHER at once.

The strongest direction for this platform is:

> A focused learning and assessment platform for structured training, gated certifications, operational compliance, learner progress profiles, and lightweight gamification.

That is different from:

- Canvas: broad academic LMS for institutions.
- Moodle: open configurable LMS framework with many plugin types.
- Open edX: MOOC-scale course delivery and authoring platform.
- TalentLMS: fast SaaS training portal for businesses.
- Docebo: enterprise learning suite with complex audiences, automation, apps, and analytics.
- CYPHER: AI-assisted, gamified, competency-based learning platform.

Your platform should compete on:

- Simple creation of structured courses and assessments.
- Strong test-taking UX.
- Clear admin operations for users, groups, assignments, and deadlines.
- Certificates/badges that are meaningful, not decorative.
- Evidence-based profiles showing verified skills.
- Gated learning paths with XP and visible progress.
- Business-ready analytics for training completion, pass rates, risk, and learner readiness.

## Reference Platform Roles

Use each platform for a specific lesson.

Canvas should teach:

- Clean course navigation.
- Assignment and quiz lifecycle.
- API-first integration surface.
- LTI/external tool strategy.
- Bulk data export and institutional reporting concepts.
- Test taker affordances: timer, question overview, flags, warnings, autosave.

Open edX should teach:

- Separation between learner LMS and authoring Studio.
- Course hierarchy and content component architecture.
- Versioned course/courseware thinking.
- MFEs and independent services as scale pressure grows.
- Extension hooks instead of hard forks.
- Problem components with attempts, submit/save/reset/show-answer rules.

Moodle should teach:

- Modular plugin architecture.
- Roles, capabilities, contexts, and enrollment as a permission system.
- Activities/resources as the atomic learning objects.
- Course completion and activity completion.
- Quiz navigation, autosave, review modes, retakes, reports.

TalentLMS should teach:

- Product simplicity.
- Admin-friendly onboarding and training management.
- Groups, branches, white-labeling, reports, automations, notifications.
- Gamification that is understandable: points, badges, levels, leaderboards, rewards.
- Business training packaging rather than academic complexity.

Docebo should teach:

- Enterprise segmentation by groups and branches.
- Gamification apps as configurable modules.
- Leaderboards with availability, anonymity, time windows, and branch segmentation.
- Contests as time-boxed engagement campaigns.
- Reward shop and plan/module packaging.

CYPHER should teach:

- Gamification at multiple scopes: course, learning path, site-wide, team.
- Periodic leveling and team competition.
- Competency-aligned progress.
- Learner-facing notifications and "why did I earn this?" transparency.
- AI-assisted content/course generation as an authoring accelerator.

## Canvas Deep Dive

### Product Shape

Canvas is a mature, institution-scale LMS. It supports courses, modules, assignments, pages, quizzes, discussions, files, grading, calendar, outcomes, rubrics, integrations, and analytics. The open-source repository is AGPL-licensed and maintained by Instructure.

Its most important lesson is not a single feature. It is the product grammar:

- Courses are the main container.
- Modules organize course flow.
- Assignments and quizzes are graded work.
- Gradebook is a central trust surface.
- Calendar and due dates make work operational.
- Course navigation is predictable.
- External tools integrate into course and assignment contexts.

For your platform, Canvas is most useful as a reference for predictable learner/admin flows, not for copying its total breadth.

### UI and UX Lessons

Canvas tends to keep learning work inside a stable course shell:

- Left navigation tells the learner where they are.
- Course content is separated into pages/modules/assignments/quizzes.
- Assignment pages show due dates, points, submission state, and attempt state.
- The learner does not need to understand the backend object model.
- Teachers can manage a course with a mix of pages, modules, assignments, quizzes, files, and discussions.

Apply this to your platform:

- Keep the learner dashboard simple: assigned work, available courses, upcoming deadlines, recent results, progress.
- Keep the course player focused: outline, current block, completion action, next action.
- Hide admin configuration concepts from learners. Learners should not see "test_config", "block_type", "assessment_visibility", or "gate_type" concepts.
- Make every action answer: "What is next?" and "What changed because I clicked this?"

### Architecture and Integration Lessons

Canvas provides a broad REST API and documents OAuth2, JSON responses, HTTPS, endpoints, and OpenAPI generation. It also supports external tools through IMS LTI, where tools can be configured at account or course level and appear in placements such as course navigation or assignments.

Implications for your platform:

- Treat every important product object as API-addressable: users, groups, courses, blocks, assessments, attempts, awards, assignments, assets, events.
- Keep browser endpoints separate from public API endpoints. Your current `web_platform.py` is already a BFF layer. Formalize it.
- Add stable IDs and public API contracts before building integrations.
- Start with webhooks/event export before full LTI. LTI is powerful but heavy.
- Plan for external assessment/content tools through a future "learning tool" abstraction.

### Data and Analytics Lessons

Canvas Data 2 is designed for low-latency bulk data access, raw LMS data, data warehouses, and custom dashboards. It offers versioned schemas and multiple export formats.

For your platform, the immediate version should be smaller:

- Define an append-only `learning_events` taxonomy and keep it clean.
- Add report tables or materialized views for common dashboards.
- Export CSV/JSON for attempts, question performance, course progress, assignments, XP, and awards.
- Version report schemas. Breaking analytics exports is a customer-facing breaking change.

### Test Taker UI Lessons

Canvas quiz UI includes:

- Timer for timed quizzes.
- Sidebar with answered/unanswered status.
- Flag questions for return.
- Due date and lock date warnings.
- Internet connection warning.
- Autosave as learner moves through quiz.
- Automatic submit when time expires.
- Resume behavior when leaving and returning, depending on settings.

Apply to your platform:

- Your current question dots are a good start. Add explicit flagged questions.
- Separate "answered", "unanswered", "flagged", "current", and "requires review" states.
- Show timer, due/auto-submit semantics, and secure-mode status in one consistent header.
- Add autosave of each answer and question time periodically, not only final submit.
- Show a final attempt summary before submit, modeled after Moodle/Canvas.
- Make warnings specific: "3 unanswered", "2 flagged", "time below 5 minutes", "secure mode violation recorded".

### What To Copy

- Stable course navigation.
- Assignment state clarity.
- REST API discipline.
- LTI-inspired external tool model later.
- Bulk data export thinking.
- Test sidebar/question overview.
- Warnings before irreversible actions.

### What Not To Copy

- Do not copy Canvas breadth too early.
- Do not build a full gradebook before your assessment/certification domain is stable.
- Do not make every course page configurable if the product's strength is guided training.
- Do not introduce LTI before API, events, auth, and data exports are solid.

## Open edX Deep Dive

### Product Shape

Open edX is built around online course creation, delivery, and analysis. Its architecture separates the learner-facing LMS from Studio, the course authoring environment. The platform includes LMS, Studio, discussions, mobile apps, analytics, background workers, search, and other services.

Key architecture facts from the official docs:

- The core service contains LMS and Studio.
- The platform is supported by independently deployed applications and micro-frontends.
- Most server-side code is Python/Django.
- LMS content is written to MongoDB.
- Background work uses Celery and Redis.
- Search uses Elasticsearch.
- Analytics work includes Aspects.
- Extension hooks use events and filters to reduce the need to fork core.

### UI and UX Lessons

Open edX learner UX is strongly courseware-oriented:

- Course units are navigated in sequence.
- Problems live inside course units, not only as standalone tests.
- Progress is course-centered.
- Learners can see problem attempts, submit, save, reset, show answer, feedback, and score depending on settings.
- Timed exams are explicit, unpausable, and auto-submit when time runs out.

Apply this to your platform:

- Keep standalone assessments, but make course-embedded assessments first-class.
- A course block should not be just a content record. It should be an interaction with state, completion rules, and event output.
- Authoring and learner rendering should be separated. Admin edits a block; learner sees a polished lesson/activity.
- Treat "assessment block" as a courseware component that can start a test attempt through the course context.

### Architecture Lessons

Open edX teaches scale evolution:

- Start with a modular core.
- Move highly independent experiences into separate frontends or services only when needed.
- Add extension points before customers start forking your code.
- Background jobs are mandatory for grading at scale, email, certificates, reports, imports, exports, and media processing.

Your platform should not jump straight to microservices. It should become a modular monolith first:

- `identity`
- `courses`
- `assessments`
- `attempts`
- `assignments`
- `assets`
- `gamification`
- `profiles`
- `analytics`
- `notifications`
- `admin`

Each module should own:

- SQLAlchemy models or table mappings.
- Pydantic schemas.
- Services/use cases.
- API router.
- Tests.
- Events emitted.

### Extension Lessons

Open edX hooks are designed to avoid modifying core code. Events notify that something happened. Filters can modify behavior before a flow continues.

For your platform:

- Introduce an internal event bus interface even if it starts in-process.
- Define events such as `attempt.started`, `attempt.submitted`, `attempt.passed`, `course.completed`, `block.completed`, `award.issued`, `assignment.overdue`, `user.created`.
- Define policy filters such as `can_start_assessment`, `can_view_review`, `calculate_attempt_score`, `award_xp`, `can_access_course`.
- Keep slow listeners out of request paths. Queue them later.

### Test Taker UI Lessons

Open edX problem UI has explicit component parts:

- Problem text.
- Response field.
- Submit.
- Attempts remaining.
- Save without grading.
- Reset.
- Show answer.
- Feedback after submit.
- Points.
- Due date.
- Randomization.
- Accessible label.

Open edX timed exams also clarify:

- The learner explicitly starts the timed exam.
- The timer cannot be paused or reset.
- Each unit/problem must be submitted for scoring.
- Time warnings change visual urgency.
- The learner can request additional time only before starting.

Apply to your platform:

- Add "save answer" autosave semantics distinct from "submit attempt".
- Display attempts remaining where relevant.
- Add per-question feedback rules for practice mode, but hide them for certification mode.
- Add accommodations/extra time at assignment/user level.
- Add "this attempt cannot be paused" language on timed tests.
- Add proper accessible labels for each question and option.

### What To Copy

- LMS/Studio separation as a mental model.
- Component/block architecture.
- Events and filters.
- Background job separation.
- Timed exam clarity.
- Problem view components.
- Accessibility and problem labels.

### What Not To Copy

- Do not adopt Open edX's full complexity or Mongo content model unless your content requires it.
- Do not split into MFEs before the frontend has module boundaries.
- Do not build MOOC-scale features before your business audience needs them.

## Moodle Deep Dive

### Product Shape

Moodle is an open-source LMS written in PHP. It is built as a core application surrounded by plugins. A Moodle installation includes code running on a PHP-capable server, a database, and a file store. It can run on one server or scale across load-balanced web servers, database clusters, and file servers.

The most important Moodle idea is modularity:

- The core provides common LMS infrastructure.
- Plugins extend specific areas.
- Plugin types are different because their responsibilities are different.
- Roles, capabilities, contexts, enrollment, groups, cohorts, activity completion, and course completion are central.

### Architecture Lessons

Moodle warns against modifying core because upgrades become painful. The maintainable path is plugin architecture.

For your platform, the equivalent is:

- Keep core stable.
- Add extension points for domain behavior.
- Keep feature modules isolated.
- Avoid one giant file for all product domains.
- Prefer additive modules over modifying shared flow logic everywhere.

The Moodle roles/capabilities/context model is especially valuable.

Current platform roles are coarse:

- `super_admin`
- `admin`
- `user`

Target permission model should support:

- Site-level roles: owner, super admin, admin, support, analyst.
- Course-level roles: course manager, author, instructor, reviewer, learner.
- Assessment-level roles: assessment author, proctor/reviewer, grader.
- Group roles: group manager, member.
- Capabilities: `course.create`, `course.publish`, `course.assign`, `assessment.publish`, `attempt.review_all`, `user.manage`, `report.view`, `award.issue`, `asset.upload`.
- Contexts: site, course, assessment, group, assignment, attempt.

This does not need to become as broad as Moodle immediately. But the data model should stop assuming that role alone answers every authorization question.

### Course and Activity Lessons

Moodle models a course as a sequence of activities/resources grouped into sections. Activities are things learners do. Resources are things learners consume. Completion is a configurable part of learning flow.

For your platform:

- Course blocks should be typed as activity/resource:
  - Resource: text, image, video, file, link.
  - Activity: assessment, checklist, survey, assignment upload, discussion prompt.
- Completion rules should be per block:
  - Manual complete.
  - View complete.
  - Video percent threshold.
  - File opened/downloaded.
  - Assessment passed.
  - Assignment submitted.
  - Instructor marked complete.
- Course completion should be a policy over required blocks, not hard-coded as count of completed required blocks only.

### Quiz UI Lessons

Moodle quiz flow includes:

- Attempt quiz now.
- Next page navigation.
- Flag question.
- Quiz navigation block to jump to any question.
- Current page highlighting.
- Locked/dependent question state.
- Finish attempt.
- Summary of attempt with unanswered alerts.
- Submit all and finish with warning.
- Autosave.
- Review screen with correct/partially correct/wrong/manual-marking states.
- Multiple attempts if enabled.
- Teacher reports, filters, regrading/commenting.

Your test runner already has question dots, section progress, timer, security banner, confirmation modal, and review. Missing Moodle-inspired pieces:

- Flag for later.
- Attempt summary page before final submit.
- Autosave indicator.
- Page/section grouping for long tests.
- Review mode taxonomy: correct, partially correct, wrong, manual marking, not shown because hidden by settings.
- Teacher override/regrade workflow for open answers and disputed questions.
- Attempt history with "best/latest/first" scoring policy.

### What To Copy

- Role/capability/context thinking.
- Plugin/module boundaries.
- Course sections plus activities/resources.
- Activity completion rules.
- Quiz summary and review taxonomy.
- Question bank thinking.

### What Not To Copy

- Do not copy Moodle's full plugin matrix early.
- Do not expose Moodle-like complexity in the learner UI.
- Do not let configurability overpower guided product defaults.

## TalentLMS Deep Dive

### Product Shape

TalentLMS is positioned for business training: fast setup, course creation, user management, automations, reports, white-labeling, groups/branches, integrations, and mobile access.

Its product lesson is speed and clarity:

- Create training quickly.
- Assign it to teams.
- Track completion.
- Automate reminders.
- Brand the portal.
- Use gamification without requiring instructional design expertise.

### Feature Lessons

TalentLMS highlights:

- AI content creation and AI test creation.
- Skills-based training.
- Multimedia course content.
- Learning paths.
- Mass actions.
- Assessments and certifications.
- SCORM, xAPI, cmi5, LTI 1.3.
- Blended learning and instructor-led sessions.
- Groups and branches.
- Discussions and notifications.
- Real-time, scheduled, custom reports.
- Timeline/audit activity.
- White-labeling, custom domain, custom mobile app.
- SSO, GDPR, certifications, accessibility.

For your platform:

- Keep "fast training operations" as a product principle.
- Add bulk assignment actions before adding exotic content types.
- Add reminders/notifications before adding marketplace features.
- Make reports actionable: who is overdue, who failed, which question is weak, which course is blocking completion.
- Branches are useful if you target multiple organizations/departments.

### Gamification Lessons

TalentLMS uses a simple understandable stack:

- Points for actions such as login, unit completion, course completion, certificate, test pass, assignment completion, discussion activity, upvotes.
- Badges for milestones such as logins, courses completed, tests passed, high scores, assignments, surveys, discussion contributions, certificates.
- Levels based on points, completed courses, or badges.
- Leaderboards ranked by levels, points, badges, courses, certifications.
- Rewards such as discounts on paid course purchases.
- Gamification drawer where learners see totals and ranking.

Important lesson: TalentLMS applies cooldowns so users cannot farm points too easily. Your XP system should do the same.

Apply to your platform:

- Keep XP event unique keys.
- Add cooldown policies for repeatable events.
- Add levels from XP and/or verified achievements.
- Add badge categories and milestone curves.
- Add a learner "gamification drawer" or compact achievement panel.
- Make point rules visible to admins.
- Make earned reasons visible to learners.

### Business Lessons

TalentLMS is SaaS, business training, and team-oriented. The platform sells outcomes:

- Onboarding.
- Compliance.
- Partner/customer training.
- Employee training.
- Upskilling/reskilling.

Your platform should choose a narrow wedge:

- Certification-heavy training.
- Internal operational readiness.
- Compliance assessments.
- Fleet/safety/process training.
- Skill profiles backed by actual tests.

Avoid a generic "LMS for everyone" pitch.

## Docebo Deep Dive

### Product Shape

Docebo is an enterprise learning platform. Its gamification is packaged as an app/module, with admin configuration, badges, points, leaderboards, contests, rewards, availability, branches, groups, anonymity, translations, and plan-level feature availability.

The product lesson is enterprise segmentation and governance.

### Gamification Lessons

Docebo's gamification features include:

- Badges with points.
- Rewards shop where points can become coins.
- Contests with goals and timeframes.
- Contest goals such as most completed courses, highest scorer, most forum helpful votes, highest course score.
- Badge assignment to top ranked users.
- Contest status and top performer views.
- Ranking recalculation by background job.
- Learner trophy/gamification area.
- Notifications around contests.

Docebo leaderboards include:

- Default leaderboard.
- Custom leaderboards.
- Availability by groups or branches.
- Segment availability by branch.
- Time windows so new learners can compete fairly.
- Anonymous leaderboards for privacy-sensitive contexts.
- Badge-specific leaderboards.
- Published/hidden status.
- Multi-language leaderboard names/content.

Apply to your platform:

- Create leaderboard scopes:
  - Site-wide.
  - Group.
  - Course.
  - Assessment.
  - Time-windowed campaign.
  - Team.
- Create leaderboard periods:
  - All time.
  - Weekly.
  - Monthly.
  - Custom contest window.
- Add privacy modes:
  - Public names.
  - Anonymous public.
  - Self plus anonymized others.
  - Admin-only.
- Add contest objects:
  - Goal.
  - Start/end.
  - Eligible audience.
  - Scoring event types.
  - Reward rules.
  - Status.
  - Finalization job.
- Move leaderboard computation out of live request paths as data grows.

### Business Lessons

Docebo treats features as modules and plans. This matters for your future platform:

- Some capabilities can be packaged as plan features:
  - Certificates.
  - Public profiles.
  - Advanced analytics.
  - White label.
  - SSO.
  - Branches.
  - Advanced gamification.
  - API/webhooks.
  - Custom domains.
- Admin UI should show unavailable features gracefully if you later add SaaS tiers.

## CYPHER Deep Dive

### Product Shape

CYPHER emphasizes AI-assisted course creation, competency-based learning, automation, analytics, UI/UX, white label, e-commerce, administration, and gamification.

Its gamification lesson is scope richness:

- Course-level games.
- Learning path games.
- Site-wide games.
- Team-based games.
- Periodic leveling.
- Points and badges based on participation, scores, and more.
- Learners see progress, ranking, what actions awarded points/badges, and notifications.
- Badge editor/custom badges.
- AI agent can create gamified, competency-based courses.

### Product Lessons

CYPHER's strongest applicable patterns:

- Competency alignment: learning activity should map to skill/mastery, not just arbitrary XP.
- Gamification should exist where learning happens, not only on a separate leaderboard page.
- Teams can make gamification cooperative, not only individual competition.
- Notifications should celebrate earned progress at the moment of earning.
- Badge design/editing matters when public profiles and certificates are part of the business value.

Apply to your platform:

- Add skills/competencies as first-class objects.
- Map assessments and course blocks to competencies.
- Show verified skill profile based on passed assessments and completed course gates.
- Add team/group leaderboard modes.
- Add periodic leveling campaigns.
- Add "why earned" detail for every badge/XP event.
- Add badge editor later, but start with badge templates plus custom SVG upload.

## Cross-Platform Comparison

### Course Model

Canvas:

- Course -> modules -> pages/assignments/quizzes/files/discussions.
- Strong assignment and gradebook connection.
- Good for institutions and general classes.

Open edX:

- Course -> sections -> subsections -> units -> components.
- Strong courseware and problem component model.
- Good for online course delivery at scale.

Moodle:

- Course -> sections -> activities/resources.
- Strong completion, enrollment, roles/capabilities, plugins.
- Good for configurable learning environments.

TalentLMS:

- Course and learning path focused.
- Fast setup and team assignment.
- Good for business training.

Docebo:

- Enterprise audiences, branches, apps, learning plans.
- Good for complex organizations.

CYPHER:

- Courses, learning paths, competencies, gamification, teams.
- Good for modern engagement-heavy learning.

Recommended target for your platform:

- Course -> chapter -> section -> block.
- Block is resource or activity.
- Assessment can be standalone or embedded as a course block.
- Learning path can come later as ordered courses/assessments with prerequisites.

### Assessment Model

Canvas:

- Assignment/quiz driven, gradebook integrated, API-accessible.

Open edX:

- Problem components inside courseware, attempts, submit/save/reset/show answer, timed/proctored flows.

Moodle:

- Quiz activity with question bank, attempts, navigation, autosave, review options, reports.

Your platform:

- Already has versioned test configs, question versions, attempts, answers, scoring, review settings, secure mode.
- Needs question bank maturity, autosave, accommodations, manual grading workflow, attempt policy, item analysis, and review modes.

### Test Taker UI

Use a hybrid:

- Canvas: timer/sidebar/warnings/autosave/flags.
- Moodle: attempt summary, quiz navigation, review taxonomy, retakes.
- Open edX: submit/save/reset/show-answer rules, accessible labels, timed exam clarity.

Target test runner structure:

1. Pre-start screen:
   - title, topic, level, duration, passing score, question count, attempts left, credit use, secure-mode policy, accommodations, start button.
2. Active attempt header:
   - timer, answered count, flagged count, section, pass threshold, save state, secure status.
3. Question navigation:
   - question grid by section, states: current, answered, unanswered, flagged, invalid, locked.
4. Question card:
   - section, type, points, prompt, accessible label, answer control, save state, flag toggle.
5. Footer:
   - previous, next, review/finish.
6. Attempt summary:
   - answered/unanswered/flagged by section, time left, final submit warning.
7. Result:
   - pass/fail/disqualified, score, percent, awarded XP/badge/certificate, next action.
8. Review:
   - obey review settings; show per-section score, wrong answers, correct answers, open answers, time spent only if enabled.

### Gamification Model

TalentLMS:

- Simple visible mechanics.

Docebo:

- Segmented leaderboards and contests.

CYPHER:

- Multi-scope and team gamification.

Recommended target:

- XP ledger remains the foundation.
- Badge engine reads event history and award rules.
- Levels are derived from XP or verified achievements.
- Leaderboards are computed views by scope and period.
- Contests are campaign objects.
- Rewards are optional and should come after anti-abuse logic.
- Skills/competencies connect gamification to real learning outcomes.

### Admin Management Model

Canvas:

- Course-oriented teacher workflows.

Moodle:

- Site admin, course roles, activity settings, plugin configuration.

TalentLMS:

- Business admin efficiency: groups, branches, mass actions, reports, automations.

Docebo:

- Enterprise audiences, app modules, branches, granular visibility.

Recommended target:

- Admin dashboard should answer:
  - What needs attention?
  - Who is overdue?
  - Which assessments are failing?
  - Which courses are incomplete?
  - Which questions are weak or ambiguous?
  - Which users/groups need assignment?
  - Which content is draft/unpublished?
- Course builder should become an authoring workflow, not just a tree editor.
- Assessment builder should separate settings, sections, question bank, publish, preview, analytics.

## Target Architecture

### Architectural Principle

Move from large-file prototype to modular monolith before considering services.

A modular monolith is the right next architecture because:

- The domain is still changing.
- Deployment is simpler.
- Database transactions remain easy.
- Most features need shared auth, courses, attempts, and events.
- Service boundaries are not proven yet.

### Proposed Backend Modules

`identity`

- Users, roles, profile settings, auth, password policy, sessions/tokens.
- Future: SSO, organizations, tenant membership.

`permissions`

- Capabilities, context roles, authorization checks.
- Future: role templates and audit logs.

`courses`

- Courses, chapters, sections, blocks, block completion policies, course publish.
- Owns learner course rendering DTOs.

`assessments`

- Test configs, sections, question banks, question versions, test versions, publish.
- Owns question validation and assessment metadata.

`attempts`

- Attempt start/submit/autosave/review, scoring, disqualification, timing.
- Owns attempt answer snapshots.

`assignments`

- Learning assignments, assessment assignments, recipients, deadlines, attempts allowed.
- Owns audience resolution.

`assets`

- Uploads, MinIO/local storage, content type validation, asset URLs, scanning hooks.

`awards`

- Certificates, badges, award visibility, PDF generation.

`gamification`

- XP events, rules, levels, leaderboards, contests, rewards, anti-abuse cooldowns.

`profiles`

- Private/public profile presentation, skill map, learner evidence, profile analytics.

`analytics`

- Question analytics, course completion reports, learner progress, exports.

`notifications`

- Email, in-app notifications, reminders, digest, assignment overdue alerts.

`integrations`

- API tokens, webhooks, future LTI, SCORM/xAPI import/export.

### Backend File Layout

Target structure:

```text
app/
  main.py
  core/
    config.py
    database.py
    security.py
    events.py
    errors.py
  identity/
    models.py
    schemas.py
    router.py
    service.py
    permissions.py
    tests/
  courses/
    models.py
    schemas.py
    router_admin.py
    router_learner.py
    service.py
    completion.py
    tests/
  assessments/
    models.py
    schemas.py
    router_admin.py
    service.py
    publish.py
    question_bank.py
    tests/
  attempts/
    models.py
    schemas.py
    router.py
    service.py
    scoring.py
    review.py
    security.py
    tests/
  assignments/
  assets/
  gamification/
  analytics/
  notifications/
  web/
```

Migration path:

- Do not rewrite all at once.
- First move pure helper functions and routers without changing behavior.
- Keep database table names stable.
- Keep API contracts stable where possible.
- Add tests around each extracted module.

### API Design

Current API mixes admin and learner endpoints in one file but uses mostly clear path namespaces.

Target conventions:

- `/auth/*`
- `/me/*`
- `/admin/users/*`
- `/admin/courses/*`
- `/admin/assessments/*`
- `/admin/assignments/*`
- `/admin/reports/*`
- `/courses/*`
- `/assessments/*`
- `/attempts/*`
- `/profiles/*`
- `/gamification/*`
- `/assets/*`

Rules:

- Admin endpoints return authoring/admin DTOs.
- Learner endpoints return only learner-safe DTOs.
- Attempt start must snapshot every field needed for history.
- Review endpoint must never leak hidden correct answers.
- Every mutation should emit a domain event.
- Every destructive admin action should be auditable.

### Event Taxonomy

Initial event names:

- `user.created`
- `user.role_changed`
- `course.created`
- `course.published`
- `course.assigned`
- `course.started`
- `course.completed`
- `block.started`
- `block.completed`
- `assessment.created`
- `assessment.published`
- `assessment.assigned`
- `attempt.started`
- `attempt.answer_saved`
- `attempt.violation_recorded`
- `attempt.submitted`
- `attempt.passed`
- `attempt.failed`
- `attempt.disqualified`
- `award.issued`
- `xp.awarded`
- `leaderboard.recalculated`
- `contest.started`
- `contest.finalized`

Event fields:

- `id`
- `event_type`
- `actor_user_id`
- `target_user_id`
- `course_id`
- `block_id`
- `assessment_id`
- `attempt_id`
- `assignment_id`
- `group_id`
- `xp`
- `metadata_json`
- `unique_key`
- `created_at`

The existing `learning_events` table is close. It should become the canonical product event ledger or be split into `events` plus `xp_events`.

### Data Model Direction

Keep:

- Published assessment versions.
- Question versions.
- Attempt answer snapshots.
- Course block progress.
- Learning event ledger.
- Award objects.
- Asset abstraction.

Add:

- Organizations/branches if multi-client use is planned.
- Capabilities/context roles.
- Skill/competency objects.
- Question bank taxonomy/tags.
- Attempt autosave records or draft answer updates.
- Accommodations: extra time, extra attempts, extended deadline.
- Manual grading queue.
- Notification table.
- Audit log table.
- Report export jobs.
- Leaderboard snapshots.
- Contest/campaign tables.
- Badge rule tables.
- Level rule tables.
- Reward rule tables.

Avoid:

- Storing important rules only in frontend state.
- Computing gamification only from current totals without event trace.
- Letting course block JSON become an unbounded dumping ground.
- Editing published assessment content in place.

## UX Blueprint

### Learner Dashboard

Purpose:

- Help learner know what to do next.

Primary zones:

- Required work: assignments due soon, overdue, blocked.
- Continue learning: courses in progress.
- Available learning: public courses and assessments.
- Progress: XP, level, streak or weekly activity, certificates/badges.
- Recent results.
- Leaderboard/social, if enabled.

UX requirements:

- Prioritize assigned work over catalog browsing.
- Show due dates and attempts remaining.
- Show "continue" instead of "open" when progress exists.
- Do not overload with admin-like metadata.
- Use filters only when lists are long.
- Add empty states that guide admin setup or learner next action.

### Course Player

Purpose:

- Give a focused learning path.

Layout:

- Persistent outline on desktop.
- Collapsible outline on mobile.
- Current block in main area.
- Clear previous/next navigation.
- Completion state near the block action.
- Assessment gates visually distinct from content blocks.

Block behavior:

- Rich text: readable, not admin-editor style.
- Video: progress saved, completion threshold clear.
- File/link: opened/downloaded state.
- Image: caption/alt support.
- Assessment: start through course context, show prerequisites.

Missing improvements:

- Preview as learner for admins.
- Draft/published indicator.
- Block dependency messages: "Complete previous required block to unlock."
- Per-block XP display only when useful.
- "Next required action" button.

### Test Taker UI

Purpose:

- Reduce anxiety and prevent accidental failure while preserving exam integrity.

Required states:

- Before start.
- Starting/loading.
- Active attempt.
- Autosaving.
- Connection issue.
- Secure-mode warning.
- Time warning.
- Submit confirmation.
- Submitted.
- Auto-submitted.
- Disqualified.
- Review available.
- Review hidden.

Header:

- Assessment title.
- Timer.
- Answered count.
- Flagged count.
- Secure status.
- Save status.

Question navigation:

- Group by section.
- Use stable cell sizes.
- States:
  - current
  - unanswered
  - answered
  - flagged
  - locked
  - invalid/incomplete

Question card:

- Section label.
- Type label.
- Points.
- Prompt.
- Answer controls.
- Flag button.
- Optional "clear answer" when allowed.

Submit summary:

- Total questions.
- Answered.
- Unanswered.
- Flagged.
- Sections incomplete.
- Time left.
- "Submit all and finish" action.

Secure-mode language:

- Say what is monitored: focus loss, hidden tab, blocked shortcuts, navigation attempts, copy/paste depending on implementation.
- Say what is not monitored: it is not webcam/screen proctoring unless a real proctoring integration exists.
- Give admin-configured violation count.

### Results and Review

Results page:

- Pass/fail/disqualified.
- Score and percent.
- Passing threshold.
- Time spent.
- Credits remaining if credits matter.
- Awards earned.
- XP earned.
- Next action: retry, review, continue course, return dashboard.

Review page:

- Respect assessment review settings.
- Show section breakdown when enabled.
- Show wrong answers when enabled.
- Show correct answers only when enabled.
- Show open answers when enabled.
- Show time spent only when enabled.
- Show "hidden by instructor settings" when something is intentionally hidden.

Admin review:

- Add manual grading queue for open answers.
- Add regrade action by question/version.
- Add comments/override score with audit log.

### Admin Dashboard

Purpose:

- Operate training, not browse database records.

Top admin KPIs:

- Active learners.
- Assigned work due this week.
- Overdue assignments.
- Course completion rate.
- Assessment pass rate.
- Average score.
- High-risk learners/groups.
- Questions with low correct percent.
- Draft content waiting for publish.

Admin tabs:

- Overview.
- Courses.
- Assessments.
- Assignments.
- Users and groups.
- Reports.
- Gamification.
- Settings.

### Course Builder

Current UI has the right object hierarchy but should become more authoring-oriented.

Target course builder:

- Left: course list and status.
- Center: outline builder.
- Right: selected item settings.
- Top: course title, draft/published status, preview, publish, assign.

Course authoring flow:

1. Create course shell.
2. Add chapters/sections.
3. Add blocks.
4. Upload/select assets.
5. Set completion rules.
6. Add assessment gates.
7. Preview as learner.
8. Publish.
9. Assign to users/groups.
10. Track progress.

Block settings should be contextual:

- Text block: editor, required, XP, completion rule.
- Video block: asset/url, threshold, strict mode, violation limit.
- Assessment block: assessment, pass required, gate type, attempts policy.
- File block: asset/url, required, open/download completion.

### Assessment Builder

Target assessment builder tabs:

- Settings: title/topic/level, status, visibility, timer, passing score, attempts, credits, review visibility, certificate/badge.
- Sections: section title/order/draw/shuffle.
- Questions: question bank list with filters, bulk actions, section assignment.
- Publish: diff draft vs last published, warnings, publish button.
- Preview: test as learner without consuming credit.
- Analytics: attempts, pass rate, item analysis.

Question authoring:

- Type-specific forms.
- Explanation/hint field.
- Difficulty.
- Tags/competencies.
- Version history.
- Clone question.
- Retire/archive question.

### Profile and Public Profile

Current profile analytics are a strong product differentiator. Refine them into a "verified skills profile."

Profile should show:

- Completed assessments.
- Pass/fail trend.
- Verified skills/competencies.
- Certificates/badges.
- Course completions.
- XP/level if gamification enabled.
- Public share controls.

Public profile should:

- Never expose private email unless explicitly allowed.
- Show only approved awards and summary.
- Have shareable certificate pages.
- Make evidence clear: which assessment/course supports the skill.

### Gamification UX

Learner-facing:

- Compact XP/level indicator.
- "What I earned" feed.
- Badge shelf.
- Leaderboard scoped to relevant group/course.
- Contest card when active.
- Team progress if team gamification exists.

Admin-facing:

- XP rules.
- Badge rules.
- Level rules.
- Leaderboard scopes.
- Contests.
- Reward rules.
- Abuse/cooldown rules.
- Visibility/privacy.

Avoid:

- Random points for meaningless activity.
- Leaderboards that demotivate new learners because all-time leaders are unreachable.
- Public ranking without privacy controls.
- XP inflation without meaning.

## Business Blueprint

### Best Market Position

The platform should be positioned as:

> A structured training and certification platform for teams that need proof of readiness.

Possible verticals:

- Fleet operations.
- Safety and compliance training.
- Internal process training.
- Customer certification.
- Partner enablement.
- Skills verification for distributed teams.

Avoid broad claims like "complete LMS for everyone" until the platform has:

- Strong tenant/organization model.
- Robust permission system.
- Integrations.
- Reporting exports.
- Stable content authoring.
- Support and compliance processes.

### Buyer Personas

Training manager:

- Needs assignable learning, deadlines, completion tracking, reports.

Operations manager:

- Needs proof that people are ready for work/processes.

Compliance owner:

- Needs certificates, audit trails, pass/fail evidence, retake policy.

Team lead:

- Needs group progress and reminders.

Learner:

- Needs clear next step, fair tests, understandable progress.

Admin:

- Needs fast user/group/content management and troubleshooting.

### Business Features To Build

Core business features:

- Organizations/branches.
- Groups.
- Bulk user import.
- Bulk assignments.
- Assignment reminders.
- Certificates.
- Public certificate verification pages.
- Reports/export.
- Audit log.
- SSO later.
- White-label theme later.
- API/webhooks later.

Pricing/package logic if SaaS:

- Starter: courses, assessments, users, basic reports.
- Pro: assignments, certificates, public profiles, advanced reports, custom branding.
- Business: groups/branches, scheduled reports, webhooks/API, advanced gamification.
- Enterprise: SSO, audit logs, custom domain, priority support, integrations, data exports.

Do not implement billing first unless needed. Implement feature gates in code only when packaging is imminent.

### Metrics That Matter

Learning metrics:

- Enrollment count.
- Start rate.
- Completion rate.
- Average progress.
- Drop-off block.
- Time to completion.

Assessment metrics:

- Attempt count.
- Pass rate.
- Average score.
- Retake rate.
- Disqualification rate.
- Time spent.
- Question correct percent.
- Question discrimination proxy.

Business metrics:

- Active learners.
- Assigned vs completed.
- Overdue count.
- Certificates issued.
- Verified profiles shared.
- Admin time saved through bulk actions.

Gamification metrics:

- XP earned.
- Badge earn rate.
- Leaderboard participation.
- Contest participation.
- Completion lift for gamified courses vs non-gamified.

## Refactoring And Product Change Phases

### Phase 0: Baseline Stabilization

Goal:

- Freeze current behavior enough to refactor safely.

Actions:

- Add a short architecture decision record describing the current FastAPI + Vue + PostgreSQL architecture.
- Add endpoint inventory generated from `platform_api.py` and `web_platform.py`.
- Add model inventory generated from SQLAlchemy models.
- Expand integration tests around:
  - login and roles
  - assessment publish
  - question versioning
  - attempt start/submit
  - review visibility
  - course gate
  - XP award idempotency
  - assignment access
- Add snapshot tests or API contract tests for learner-safe attempt start/review payloads.
- Add lint/format workflow if not present.
- Add database migration check in CI/local script.

Deliverable:

- Current behavior is documented and protected.

Success criteria:

- Refactors can move code without changing test outcomes.

### Phase 1: Split The Backend Modular Monolith

Goal:

- Reduce `platform_api.py` risk without changing product behavior.

Actions:

- Create `app/` package and move configuration/database/security first.
- Move models by domain or keep a temporary central `models.py` while routers/services are extracted.
- Extract routers:
  - auth
  - admin users
  - admin assessments
  - learner assessments
  - attempts
  - courses
  - assignments
  - profiles
  - assets
  - gamification
- Extract services from endpoint functions.
- Keep endpoint paths compatible.
- Keep old `platform_api.py` as a thin import/compatibility entry point during transition.

Deliverable:

- Same app behavior, but code has domain boundaries.

Success criteria:

- No single backend file owns unrelated domains.
- New feature work has an obvious module home.

### Phase 2: Harden Domain Models

Goal:

- Make the data model ready for serious LMS use.

Actions:

- Add organizations/branches if the product will serve more than one client/team.
- Add context roles/capabilities or at least a capability service behind current roles.
- Add competencies/skills.
- Add question tags/difficulty/competency mapping.
- Add attempt autosave table or endpoint.
- Add accommodations: extra time, attempts, deadline extension.
- Add manual grading queue for open questions.
- Add audit log.
- Add notification table.
- Add leaderboard snapshots.

Deliverable:

- Database supports next product layer without hacks.

Success criteria:

- Course, assessment, assignment, attempt, XP, and award data can answer audit/reporting questions.

### Phase 3: Assessment Engine Upgrade

Goal:

- Bring the test engine closer to Canvas/Moodle/Open edX quality.

Actions:

- Add answer autosave endpoint.
- Add flagged questions.
- Add submit summary.
- Add per-question explanation/hints.
- Add question bank tags and difficulty.
- Add manual grading for open questions.
- Add partial credit support for multiple-select if desired.
- Add attempt policies:
  - first score
  - latest score
  - best score
  - average score
- Add accommodations.
- Add regrade by question version.
- Add more precise secure-mode events.

Deliverable:

- Test runner and backend support high-trust assessments.

Success criteria:

- Learners do not lose work accidentally.
- Admins can explain every score.
- Historical attempts remain stable after question edits.

### Phase 4: Learner UI Rebuild

Goal:

- Make learner experience feel like a polished product, not an admin-adjacent UI.

Actions:

- Split Vue app into components or migrate to a modern build pipeline if desired.
- Rebuild dashboard around "next required action."
- Rebuild course player with outline, block renderer, next/previous, completion clarity.
- Rebuild test runner with autosave, flags, question states, summary.
- Add mobile responsive behavior for course and test.
- Add consistent loading/error/empty states.
- Add accessibility pass:
  - labels
  - focus order
  - keyboard
  - color contrast
  - screen reader states for quiz progress.

Deliverable:

- Learner UI is simple, confident, and mobile-tolerant.

Success criteria:

- A new learner can complete an assigned course and assessment without training.

### Phase 5: Admin UX Rebuild

Goal:

- Turn admin screens into workflows.

Actions:

- Build admin overview with operational KPIs.
- Redesign course builder:
  - outline
  - selected item settings
  - preview
  - publish
  - assign
- Redesign assessment builder:
  - settings
  - sections
  - questions
  - publish diff
  - preview
  - analytics
- Add user/group bulk operations.
- Add assignment wizard:
  - choose target
  - choose audience
  - set deadline/attempts/credits
  - review
  - publish assignment.
- Add draft/published state clarity everywhere.

Deliverable:

- Admins can create and launch training without understanding database structure.

Success criteria:

- Course creation, assessment publish, and assignment can be completed in one coherent flow.

### Phase 6: Productize Gamification

Goal:

- Move from XP/leaderboard features to a configurable motivation system.

Actions:

- Define XP rules table.
- Define badge rules table.
- Define level rules.
- Add cooldowns/anti-farming policies.
- Add leaderboards by scope and period.
- Add contests.
- Add team leaderboard mode.
- Add learner gamification panel.
- Add "why earned" detail.
- Add admin gamification settings.
- Add privacy controls.

Deliverable:

- TalentLMS simplicity plus Docebo segmentation plus CYPHER multi-scope gamification.

Success criteria:

- Admin can configure basic gamification without code.
- Learner understands progress and rewards.
- New learners are not permanently disadvantaged by all-time leaderboards.

### Phase 7: Analytics And Reporting

Goal:

- Make data useful for business decisions.

Actions:

- Normalize event taxonomy.
- Add report endpoints:
  - course progress
  - assignment status
  - assessment results
  - question analytics
  - learner profile evidence
  - XP/badge activity
- Add CSV exports.
- Add scheduled reports later.
- Add dashboard cards for risk and overdue work.
- Add question quality signals.
- Add admin audit export.

Deliverable:

- Reports become a product feature, not only developer diagnostics.

Success criteria:

- Training manager can answer who is ready, who is blocked, and what content is weak.

### Phase 8: Integrations

Goal:

- Prepare for real business ecosystems.

Actions:

- Add API token management.
- Add webhooks for major events.
- Add import/export for users/groups.
- Add SCORM/xAPI investigation if content interoperability matters.
- Add LTI provider/consumer investigation after API/webhooks are stable.
- Add SSO only when organization model is ready.

Deliverable:

- Platform can connect to HR, CRM, reporting, and external learning tools.

Success criteria:

- Integrations do not require direct database access.

### Phase 9: Enterprise Readiness

Goal:

- Make the platform deployable and supportable for paying organizations.

Actions:

- Add tenant/organization isolation if needed.
- Add backup/restore guide.
- Add security hardening:
  - password policy
  - session expiry
  - rate limits
  - audit logs
  - file scanning hook
  - CSP review
- Add observability:
  - structured logs
  - metrics
  - health checks
  - job monitoring.
- Add data retention policy.
- Add admin support tooling.
- Add accessibility review.

Deliverable:

- Platform can be operated with confidence.

Success criteria:

- Incidents can be diagnosed, data can be exported, and admins can trust records.

### Phase 10: Monetization And Packaging

Goal:

- Turn platform capabilities into sellable packages.

Actions:

- Define product plans.
- Add feature flags.
- Add organization settings.
- Add white-label theme settings.
- Add custom domain support if hosted.
- Add billing only if SaaS model is confirmed.
- Add public marketing proof: certificates, public profiles, customer training outcomes.

Deliverable:

- The product can be sold without custom engineering for every client.

Success criteria:

- Features map cleanly to business value and plan boundaries.

## Immediate Backlog

### Quick Wins

- Add flagged questions in the test runner.
- Add autosave endpoint and frontend save indicator.
- Add attempt summary before final submit.
- Add question explanation field.
- Add admin preview as learner for courses and assessments.
- Add "draft vs published" copy in admin screens.
- Add CSV exports for assignments, attempts, and course progress.
- Add XP earned feed on learner profile/dashboard.
- Add leaderboard period filter: weekly/monthly/all-time.
- Add explicit secure-mode explanation on test start.

### Medium Work

- Extract backend routers and services.
- Split Vue app into components.
- Add manual grading queue.
- Add skills/competencies.
- Add assignment reminder notifications.
- Add capability service.
- Add organizations/branches if needed.
- Add gamification rules UI.
- Add report dashboard.
- Add audit log.

### Strategic Work

- Course authoring redesign.
- Assessment builder redesign.
- Event-driven gamification.
- Contest system.
- Team gamification.
- API tokens and webhooks.
- SSO and white-labeling.
- Public certificate verification.
- SCORM/xAPI/LTI research and prototype.

## Recommended Build Order

If the goal is a serious new beginning, the most pragmatic order is:

1. Stabilize tests and endpoint contracts.
2. Split backend into modules.
3. Add autosave/flag/summary to test taker UI.
4. Redesign learner course/test flow.
5. Redesign admin authoring workflows.
6. Add competencies and question bank maturity.
7. Productize gamification.
8. Build analytics and exports.
9. Add integrations.
10. Add enterprise packaging.

This order protects the most important asset first: trust in assessments and learner progress data.

## Final Product Principles

- Learners should always know what to do next.
- Admins should be guided through workflows, not forced to edit raw structures.
- Published assessment history must be immutable.
- Every score must be explainable.
- Every badge/XP award must be traceable.
- Gamification must motivate learning, not reward noise.
- Reports must answer operational questions.
- Integrations should use APIs/events, not database access.
- Architecture should become modular before it becomes distributed.
- The product should be narrower than Canvas/Moodle/Open edX but cleaner for its chosen business use case.
