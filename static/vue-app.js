const { createApp } = Vue;

const PUBLIC_PROFILE_COLOR_DEFAULTS = Object.freeze({
    public_profile_accent_color: "#28566a",
    public_profile_page_background_color: "#0f1418",
    public_profile_panel_color: "#151b20",
    public_profile_text_color: "#f4f7f8",
    public_profile_muted_color: "#aebbc4",
    public_profile_border_color: "#35414a",
    public_profile_success_color: "#8fd19e",
    public_profile_failure_color: "#ff9187",
    public_profile_warning_color: "#e5bb76",
    public_profile_banner_overlay_color: "#071014",
});

const PUBLIC_PROFILE_COSMETIC_DEFAULTS = Object.freeze({
    public_profile_panel_opacity: 94,
    public_profile_block_opacity: 88,
    public_profile_background_dim: 60,
    public_profile_background_blur: 0,
    public_profile_banner_height: 160,
    public_profile_banner_opacity: 58,
    public_profile_banner_depth: 360,
    public_profile_card_radius: 8,
    public_profile_content_width: 1120,
    public_profile_section_gap: 18,
    public_profile_avatar_shape: "circle",
    public_profile_animation_style: "none",
});

const PUBLIC_PROFILE_SECTION_DEFS = Object.freeze([
    { key: "score", label: "Score ring", flag: "public_profile_show_score", icon: "bi-speedometer2" },
    { key: "outcomes", label: "Outcome mix", flag: "public_profile_show_outcomes", icon: "bi-pie-chart" },
    { key: "totals", label: "Attempt totals", flag: "public_profile_show_totals", icon: "bi-123" },
    { key: "topics", label: "Topic map", flag: "public_profile_show_topics", icon: "bi-diagram-3" },
    { key: "weekly", label: "Weekly activity", flag: "public_profile_show_weekly", icon: "bi-calendar-week" },
    { key: "recent", label: "Recent attempts", flag: "public_profile_show_recent", icon: "bi-clock-history" },
    { key: "achievements", label: "Achievements", flag: "show_public_awards", icon: "bi-award" },
]);
const PUBLIC_PROFILE_DEFAULT_SECTION_ORDER = PUBLIC_PROFILE_SECTION_DEFS.map((item) => item.key).join(",");
const PUBLIC_PROFILE_SCORE_SECTION_KEYS = Object.freeze(["score", "outcomes", "totals"]);
const PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT = 6;
const PUBLIC_PROFILE_RECENT_ATTEMPTS_MAX = 20;
const PUBLIC_PROFILE_SECTION_LAYOUT_DEFAULTS = Object.freeze({
    score: { width: "half", density: "normal", align: "stretch" },
    outcomes: { width: "half", density: "normal", align: "stretch" },
    totals: { width: "full", density: "compact", align: "stretch" },
    topics: { width: "full", density: "normal", align: "stretch" },
    weekly: { width: "half", density: "normal", align: "stretch" },
    recent: { width: "half", density: "normal", align: "stretch" },
    achievements: { width: "full", density: "compact", align: "stretch" },
});
const PUBLIC_PROFILE_SECTION_WIDTH_OPTIONS = Object.freeze([
    { value: "full", label: "Full", span: 12 },
    { value: "wide", label: "Wide", span: 8 },
    { value: "half", label: "Half", span: 6 },
    { value: "third", label: "Third", span: 4 },
]);
const PUBLIC_PROFILE_SECTION_DENSITY_OPTIONS = Object.freeze([
    { value: "compact", label: "Compact", min: 76, padding: 10 },
    { value: "normal", label: "Normal", min: 112, padding: 14 },
    { value: "tall", label: "Tall", min: 176, padding: 18 },
]);
const PUBLIC_PROFILE_SECTION_ALIGN_OPTIONS = Object.freeze([
    { value: "stretch", label: "Stretch" },
    { value: "left", label: "Left" },
    { value: "center", label: "Center" },
    { value: "right", label: "Right" },
]);
const PUBLIC_PROFILE_ANIMATION_OPTIONS = Object.freeze([
    { value: "none", label: "None" },
    { value: "breath", label: "Calm breath" },
    { value: "shine", label: "Progress light" },
    { value: "glow", label: "Edge glow" },
    { value: "float", label: "Slow drift" },
    { value: "pulse", label: "Data pulse" },
]);

createApp({
    data() {
        return {
            booting: true,
            busy: false,
            authenticated: false,
            me: null,
            view: "dashboard",
            theme: "light",
            profileMenuOpen: false,
            error: "",
            success: "",
            notifications: [],
            notificationSeq: 0,
            notificationTimers: {},
            login: {
                username: "",
                password: "",
            },
            testSearchQuery: "",
            selectedTopicFilter: "",
            profileTrendRange: "7d",
            profileTooltip: {
                visible: false,
                text: "",
                x: 0,
                y: 0,
            },
            commentDrafts: {},
            commentVisibleCounts: {},
            resultsModal: {
                open: false,
                loading: false,
                test: null,
                attempts: [],
            },
            attemptReview: {
                loading: false,
                data: null,
            },
            testSession: {
                active: false,
                loading: false,
                submitting: false,
                submit_confirm_open: false,
                test: null,
                attempt_id: 0,
                duration_seconds: 0,
                remaining_seconds: 0,
                passing_percent: 0,
                remaining_credits: 0,
                assignment_id: 0,
                max_violations: 3,
                violation_count: 0,
                last_violation_at: 0,
                security_message: "",
                questions: [],
                current_index: 0,
                answers: {},
                time_spent_seconds: {},
                question_started_at: 0,
                result: null,
                timer_id: null,
            },
            courseSession: {
                loading: false,
                course_id: 0,
                course: null,
                mode: "home",
                active_block_id: 0,
                media_watch: {},
                block_responses: {},
            },
            dashboard: {
                profile: {
                    user: { credits: 0 },
                    tests_done: 0,
                    passed_tests: 0,
                    failed_tests: 0,
                    disqualified_tests: 0,
                    abandoned_tests: 0,
                    success_rate_percent: 0,
                },
                social_dashboard: {
                    tests: [],
                    courses: [],
                    assignments: [],
                    learning_assignments: [],
                    active_users: [],
                    recent_results: [],
                    following_user_ids: [],
                    leaderboard: [],
                },
                comments_by_test: {},
            },
            profile: {
                profile: {
                    user: { username: "", email: "", credits: 0, profile_public: false, profile_picture_url: "", show_public_awards: false },
                    tests_done: 0,
                    passed_tests: 0,
                    failed_tests: 0,
                    disqualified_tests: 0,
                    abandoned_tests: 0,
                    success_rate_percent: 0,
                },
                my_results: [],
            },
            settings: {
                loading: false,
                saving: false,
                form: {
                    profile_public: false,
                    profile_picture_url: "",
                    profile_picture_file_name: "",
                    show_public_awards: false,
                    public_profile_headline: "",
                    public_profile_bio: "",
                    public_profile_background_url: "",
                    public_profile_background_file_name: "",
                    public_profile_page_background_url: "",
                    public_profile_page_background_file_name: "",
                    ...PUBLIC_PROFILE_COLOR_DEFAULTS,
                    ...PUBLIC_PROFILE_COSMETIC_DEFAULTS,
                    public_profile_section_order: PUBLIC_PROFILE_DEFAULT_SECTION_ORDER,
                    public_profile_section_layout: JSON.parse(JSON.stringify(PUBLIC_PROFILE_SECTION_LAYOUT_DEFAULTS)),
                    public_profile_show_avatar: true,
                    public_profile_show_banner: true,
                    public_profile_show_bio: true,
                    public_profile_show_stats: true,
                    public_profile_show_score: true,
                    public_profile_show_outcomes: true,
                    public_profile_show_totals: true,
                    public_profile_show_topics: true,
                    public_profile_show_recent: true,
                    public_profile_recent_attempts_limit: PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT,
                    public_profile_show_weekly: true,
                    public_profile_show_email: false,
                    public_profile_show_role: true,
                },
                profile_picture_uploading: false,
                profile_background_uploading: false,
                profile_page_background_uploading: false,
                selected_profile_section_key: "score",
            },
            publicProfile: {
                loading: false,
                username: "",
                data: null,
            },
            admin: {
                users: [],
                test_configs: [],
                courses: [],
                sections: [],
                questions: [],
                assignments: [],
                learning_assignments: [],
                groups: [],
                access: {
                    modalOpen: false,
                    mode: "assessment",
                    users: [],
                    courseGrants: [],
                    testGrants: [],
                    courseGrantForm: {
                        user_id: "",
                        permission: "course.edit",
                    },
                    testGrantForm: {
                        user_id: "",
                        permission: "assessment.edit",
                    },
                },
                analytics: [],
                activeTab: "tests",
                catalogCollapsed: false,
                assignmentModalOpen: false,
                groupModalOpen: false,
                assignmentUserSearch: "",
                assignmentGroupSearch: "",
                groupUserSearch: "",
                testSearchQuery: "",
                testFilters: {
                    status: "",
                    topic: "",
                    duration_min: "",
                    duration_max: "",
                    passing_min: "",
                    passing_max: "",
                },
                userSearchQuery: "",
                selectedTestConfigId: 0,
                selectedCourseId: 0,
                selectedUserId: 0,
                selectedUserAttemptId: 0,
                selectedQuestionIds: [],
                collapsedSectionIds: [],
                selectedUserStats: null,
                userModalOpen: false,
                createUser: {
                    username: "",
                    email: "",
                    password: "",
                    role: "user",
                    credits: 0,
                },
                editUser: {
                    username: "",
                    email: "",
                    role: "user",
                    credits: 0,
                    is_active: true,
                    password: "",
                    credits_to_add: 1,
                },
                testFormMode: "create",
                userFormMode: "create",
                testModalOpen: false,
                testForm: {
                    id: 0,
                    topic_name: "",
                    level_name: "",
                    duration_minutes: 15,
                    passing_percent: 60,
                    questions_per_attempt: 0,
                    shuffle_options: true,
                    max_cheat_violations: 3,
                    is_active: true,
                    status: "draft",
                    review_show_section_breakdown: true,
                    review_show_wrong_answers: true,
                    review_show_correct_answers: true,
                    review_show_open_answers: true,
                    review_show_time_spent: true,
                    certificate_enabled: false,
                    badge_enabled: false,
                    badge_threshold_percent: 90,
                    badge_asset: "",
                    badge_asset_name: "",
                    assessment_visibility: "public",
                },
                courseFormMode: "idle",
                courseModalOpen: false,
                courseOverviewModalOpen: false,
                courseAuthoringModalOpen: false,
                courseBuilderTab: "overview",
                courseReadiness: null,
                courseLearners: [],
                courseAnalytics: null,
                courseActivity: [],
                courseLaunchForm: {
                    access_mode: "private",
                    title: "",
                    deadline_at: "",
                    user_ids: [],
                    group_ids: [],
                },
                courseLaunchUserSearch: "",
                courseLaunchGroupSearch: "",
                courseAuthoringForm: {
                    title: "",
                    audience: "",
                    goal: "",
                    level: "",
                    duration_minutes: 120,
                    skills_text: "",
                },
                courseAuthoringSuggestion: null,
                courseForm: {
                    id: 0,
                    title: "",
                    subtitle: "",
                    summary: "",
                    level: "",
                    language: "English",
                    instructor_name: "",
                    estimated_minutes: 0,
                    skills_text: "",
                    learning_objectives_text: "",
                    visibility: "private",
                    status: "draft",
                    cover_url: "",
                    xp_reward: 100,
                    completion_badge_enabled: true,
                    certificate_enabled: false,
                    badge_enabled: true,
                    strict_media: false,
                    max_media_violations: 3,
                },
                chapterForm: {
                    title: "",
                    description: "",
                    estimated_minutes: 0,
                    learning_objectives_text: "",
                    position: "",
                },
                courseChapterCreateModalOpen: false,
                courseChapterModalOpen: false,
                courseChapterEditForm: {
                    id: 0,
                    title: "",
                    description: "",
                    estimated_minutes: 0,
                    learning_objectives_text: "",
                    position: "",
                },
                courseSectionForm: {
                    chapter_id: 0,
                    title: "",
                    description: "",
                    estimated_minutes: 0,
                    position: "",
                },
                courseSectionCreateModalOpen: false,
                courseSectionModalOpen: false,
                courseSectionEditForm: {
                    id: 0,
                    title: "",
                    description: "",
                    estimated_minutes: 0,
                    position: "",
                },
                courseBlockForm: {
                    id: 0,
                    section_id: 0,
                    title: "",
                    description: "",
                    block_type: "rich_text",
                    required: true,
                    content_html: "",
                    project_instructions: "",
                    discussion_prompt: "",
                    estimated_minutes: 0,
                    alt_text: "",
                    transcript: "",
                    source_label: "",
                    rubric_text: "",
                    completion_rule: "manual",
                    external_url: "",
                    asset_id: 0,
                    asset_label: "",
                    test_config_id: 0,
                    gate_type: "none",
                    completion_threshold_percent: 95,
                    strict_media: false,
                    max_media_violations: 3,
                    xp_reward: 10,
                },
                courseBlockDraftOpen: false,
                courseBlockModalOpen: false,
                courseBlockFocusField: "",
                coursePreviewBlockId: 0,
                coursePreviewCollapsed: false,
                coursePreviewWidth: 390,
                coursePreviewResizing: false,
                courseAssetUploading: false,
                courseSortSaving: false,
                analyticsTestConfigId: 0,
                assignmentFormMode: "create",
                assignmentForm: {
                    id: 0,
                    test_config_id: 0,
                    title: "",
                    deadline_at: "",
                    attempts_allowed: 1,
                    required: true,
                    pass_required: true,
                    consume_credits: false,
                    is_active: true,
                    user_ids: [],
                    group_ids: [],
                    user_ids_text: "",
                    group_ids_text: "",
                },
                groupForm: {
                    name: "",
                    description: "",
                    user_ids: [],
                    user_ids_text: "",
                },
                csvImport: {
                    open: false,
                    test_config_id: 0,
                    file: null,
                    result: null,
                },
                sectionModalOpen: false,
                sectionModalMode: "create",
                sectionForm: {
                    id: 0,
                    test_config_id: 0,
                    title: "",
                    questions_per_attempt: 0,
                    shuffle_questions: true,
                    position: 1,
                },
                batchModalOpen: false,
                batchForm: {
                    section_id: 0,
                    points: "",
                },
                questionModalOpen: false,
                questionModalMode: "create",
                questionForm: {
                    id: 0,
                    test_config_id: 0,
                    section_id: 0,
                    question_text: "",
                    question_type: "one_answer",
                    points: 1,
                    options: ["", "", "", ""],
                    correct_indices: [],
                    accepted_answers_text: "",
                },
                confirmModalOpen: false,
                confirmModal: {
                    title: "",
                    message: "",
                    action: "",
                },
            },
        };
    },
    computed: {
        isAdmin() {
            return Boolean(this.me?.can_use_studio);
        },
        weeklyLeaderboard() {
            const results = this.dashboard?.social_dashboard?.recent_results || [];
            const cutoff = Date.now() - 7 * 24 * 60 * 60 * 1000;
            const grouped = new Map();

            for (const result of results) {
                const endedAt = result.ended_at ? new Date(result.ended_at).getTime() : 0;
                if (!endedAt || endedAt < cutoff) continue;
                const key = String(result.user_id || result.username || "");
                if (!key) continue;
                const current = grouped.get(key) || {
                    id: result.user_id,
                    username: result.username,
                    role: result.role || "user",
                    tests_done: 0,
                    passed_tests: 0,
                    success_total: 0,
                };
                current.tests_done += 1;
                current.passed_tests += result.passed ? 1 : 0;
                current.success_total += Number(result.success_percent) || 0;
                grouped.set(key, current);
            }

            const weekly = Array.from(grouped.values()).map((user) => ({
                id: user.id,
                username: user.username,
                role: user.role || "user",
                tests_done: user.tests_done,
                success_rate_percent: user.tests_done ? (user.passed_tests / user.tests_done) * 100 : 0,
                average_score_percent: user.tests_done ? user.success_total / user.tests_done : 0,
            }));

            const fallback = (this.dashboard?.social_dashboard?.active_users || []).map((user) => ({
                ...user,
                average_score_percent: Number(user.success_rate_percent) || 0,
            }));

            const source = weekly.length ? weekly : fallback;
            return source
                .slice()
                .sort((a, b) => {
                    const successDelta = (Number(b.success_rate_percent) || 0) - (Number(a.success_rate_percent) || 0);
                    if (successDelta) return successDelta;
                    const testsDelta = (Number(b.tests_done) || 0) - (Number(a.tests_done) || 0);
                    if (testsDelta) return testsDelta;
                    return String(a.username || "").localeCompare(String(b.username || ""));
                })
                .slice(0, 5);
        },
        topUserRankMap() {
            const byId = {};
            const byUsername = {};
            this.weeklyLeaderboard.slice(0, 3).forEach((user, index) => {
                const rank = index + 1;
                const label = ["Gold", "Silver", "Bronze"][index] || "Ranked";
                const item = { rank, label };
                const id = Number(user.id);
                if (Number.isFinite(id) && id > 0) byId[id] = item;
                const username = String(user.username || "").trim().toLowerCase();
                if (username) byUsername[username] = item;
            });
            return { byId, byUsername };
        },
        filteredTests() {
            const tests = this.dashboard?.social_dashboard?.tests || [];
            const query = this.testSearchQuery.trim().toLowerCase();
            return tests.filter((test) => {
                if (this.selectedTopicFilter && test.topic_name !== this.selectedTopicFilter) return false;
                const title = `${test.topic_name || ""} ${test.level_name || ""}`.toLowerCase();
                return !query || title.includes(query);
            });
        },
        filteredCourses() {
            const courses = this.dashboard?.social_dashboard?.courses || [];
            const query = this.testSearchQuery.trim().toLowerCase();
            return courses.filter((course) => {
                const title = `${course.title || ""} ${course.summary || ""}`.toLowerCase();
                return !query || title.includes(query);
            });
        },
        allLearningAssignments() {
            return this.dashboard?.social_dashboard?.learning_assignments || [];
        },
        availableTopics() {
            const topics = new Set();
            for (const test of this.dashboard?.social_dashboard?.tests || []) {
                if (test.topic_name) topics.add(test.topic_name);
            }
            return Array.from(topics).sort((a, b) => a.localeCompare(b));
        },
        testCurrentQuestion() {
            return this.testSession.questions[this.testSession.current_index] || null;
        },
        testAnsweredCount() {
            return (this.testSession.questions || []).filter((question) => {
                const answer = this.testSession.answers?.[question.id];
                if (Array.isArray(answer)) return answer.length > 0;
                return answer !== undefined && String(answer).trim().length > 0;
            }).length;
        },
        testSectionProgress() {
            const rows = [];
            const byTitle = new Map();
            for (const question of this.testSession.questions || []) {
                const title = question.section_title || "Main Section";
                if (!byTitle.has(title)) {
                    byTitle.set(title, { title, answered: 0, total: 0 });
                    rows.push(byTitle.get(title));
                }
                const item = byTitle.get(title);
                item.total += 1;
                const answer = this.testSession.answers?.[question.id];
                const answered = Array.isArray(answer)
                    ? answer.length > 0
                    : answer !== undefined && String(answer).trim().length > 0;
                if (answered) item.answered += 1;
            }
            return rows;
        },
        currentSectionProgressLabel() {
            const title = this.testCurrentQuestion?.section_title || "Main Section";
            const section = this.testSectionProgress.find((item) => item.title === title);
            return section ? `${section.title} ${section.answered}/${section.total} answered` : "";
        },
        testUnansweredCount() {
            return Math.max((this.testSession.questions.length || 0) - this.testAnsweredCount, 0);
        },
        testProgressPercent() {
            const total = this.testSession.questions.length || 1;
            return Math.round(((this.testSession.current_index + 1) / total) * 100);
        },
        testTimerLabel() {
            const seconds = Math.max(Number(this.testSession.remaining_seconds) || 0, 0);
            const minutes = Math.floor(seconds / 60);
            const remainder = seconds % 60;
            return `${String(minutes).padStart(2, "0")}:${String(remainder).padStart(2, "0")}`;
        },
        userResults() {
            const results = this.dashboard?.social_dashboard?.recent_results || [];
            const userId = Number(this.me?.id || 0);
            return results.filter((item) => Number(item.user_id) === userId);
        },
        dashboardStats() {
            const profile = this.dashboard?.profile || {};
            const user = profile.user || {};
            const testsDone = Number(profile.tests_done) || 0;
            const successRate = Number(profile.success_rate_percent) || 0;
            const passed = Number(profile.passed_tests) || Math.round((testsDone * successRate) / 100);
            const failed = Number(profile.failed_tests) || Math.max(testsDone - passed, 0);
            const disqualified = Number(profile.disqualified_tests) || 0;
            const abandoned = Number(profile.abandoned_tests) || 0;
            const activeTests = this.dashboard?.social_dashboard?.tests?.length || 0;
            const credits = Number(user.credits) || 0;
            return {
                testsDone,
                successRate,
                passed,
                failed,
                disqualified,
                abandoned,
                activeTests,
                credits,
            };
        },
        profileStats() {
            const profile = this.profile?.profile || {};
            const user = profile.user || {};
            return {
                username: user.username || "",
                email: user.email || "",
                role: user.role || "user",
                credits: Number(user.credits) || 0,
                profilePublic: Boolean(user.profile_public),
                profilePictureUrl: user.profile_picture_url || "",
                showPublicAwards: Boolean(user.show_public_awards),
                testsDone: Number(profile.tests_done) || 0,
                passed: Number(profile.passed_tests) || 0,
                failed: Number(profile.failed_tests) || 0,
                disqualified: Number(profile.disqualified_tests) || 0,
                abandoned: Number(profile.abandoned_tests) || 0,
                successRate: Number(profile.success_rate_percent) || 0,
            };
        },
        settingsPublicProfileUrl() {
            const username = String(this.me?.username || "").trim();
            if (!username) return "";
            return `${window.location.origin}/profile/${encodeURIComponent(username)}`;
        },
        publicProfileStats() {
            const data = this.publicProfile.data || {};
            return {
                username: data.username || this.publicProfile.username || "",
                email: data.email || "",
                role: data.role || "",
                profilePictureUrl: data.profile_picture_url || "",
                profilePublic: Boolean(data.profile_public),
                message: data.message || "",
                showPublicAwards: Boolean(data.show_public_awards),
                headline: data.public_profile_headline || "",
                bio: data.public_profile_bio || "",
                backgroundUrl: data.public_profile_background_url || "",
                pageBackgroundUrl: data.public_profile_page_background_url || "",
                accentColor: data.public_profile_accent_color || PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_accent_color,
                pageBackgroundColor: data.public_profile_page_background_color || PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_page_background_color,
                panelColor: data.public_profile_panel_color || PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_panel_color,
                textColor: data.public_profile_text_color || PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_text_color,
                mutedColor: data.public_profile_muted_color || PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_muted_color,
                borderColor: data.public_profile_border_color || PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_border_color,
                successColor: data.public_profile_success_color || PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_success_color,
                failureColor: data.public_profile_failure_color || PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_failure_color,
                warningColor: data.public_profile_warning_color || PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_warning_color,
                bannerOverlayColor: data.public_profile_banner_overlay_color || PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_banner_overlay_color,
                panelOpacity: Number(data.public_profile_panel_opacity ?? PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_panel_opacity),
                blockOpacity: Number(data.public_profile_block_opacity ?? PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_block_opacity),
                backgroundDim: Number(data.public_profile_background_dim ?? PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_background_dim),
                backgroundBlur: Number(data.public_profile_background_blur ?? PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_background_blur),
                bannerHeight: Number(data.public_profile_banner_height ?? PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_banner_height),
                bannerOpacity: Number(data.public_profile_banner_opacity ?? PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_banner_opacity),
                bannerDepth: Number(data.public_profile_banner_depth ?? PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_banner_depth),
                cardRadius: Number(data.public_profile_card_radius ?? PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_card_radius),
                contentWidth: Number(data.public_profile_content_width ?? PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_content_width),
                sectionGap: Number(data.public_profile_section_gap ?? PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_section_gap),
                avatarShape: data.public_profile_avatar_shape || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_avatar_shape,
                animationStyle: data.public_profile_animation_style || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_animation_style,
                sectionOrder: data.public_profile_section_order || PUBLIC_PROFILE_DEFAULT_SECTION_ORDER,
                sectionLayout: this.normalizedPublicProfileSectionLayout(data.public_profile_section_layout),
                showAvatar: data.public_profile_show_avatar !== false,
                showBanner: data.public_profile_show_banner !== false,
                showBio: data.public_profile_show_bio !== false,
                showStats: data.public_profile_show_stats !== false,
                showScore: (data.public_profile_show_score ?? data.public_profile_show_stats) !== false,
                showOutcomes: (data.public_profile_show_outcomes ?? data.public_profile_show_stats) !== false,
                showTotals: (data.public_profile_show_totals ?? data.public_profile_show_stats) !== false,
                showTopics: data.public_profile_show_topics !== false,
                showRecent: data.public_profile_show_recent !== false,
                recentAttemptsLimit: this.publicProfileRecentAttemptsLimit(data.public_profile_recent_attempts_limit),
                showWeekly: data.public_profile_show_weekly !== false,
                showEmail: Boolean(data.public_profile_show_email),
                showRole: data.public_profile_show_role !== false,
                testsDone: Number(data.tests_done) || 0,
                passed: Number(data.passed_tests) || 0,
                failed: Number(data.failed_tests) || 0,
                disqualified: Number(data.disqualified_tests) || 0,
                abandoned: Number(data.abandoned_tests) || 0,
                successRate: Number(data.success_rate_percent) || 0,
                averageScore: Number(data.average_score_percent) || 0,
                bestScore: Number(data.best_score_percent) || 0,
                topicStats: Array.isArray(data.topic_stats) ? data.topic_stats : [],
                recentResults: Array.isArray(data.recent_results) ? data.recent_results : [],
                weeklyActivity: Array.isArray(data.weekly_activity) ? data.weekly_activity : [],
                awards: Array.isArray(data.awards) ? data.awards : [],
            };
        },
        publicProfileThemeStyle() {
            const color = (value, fallback) => /^#[0-9a-fA-F]{6}$/.test(value || "") ? value : fallback;
            return {
                "--public-accent": color(this.publicProfileStats.accentColor, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_accent_color),
                "--public-page-color": color(this.publicProfileStats.pageBackgroundColor, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_page_background_color),
                "--public-panel-color": color(this.publicProfileStats.panelColor, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_panel_color),
                "--public-text-color": color(this.publicProfileStats.textColor, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_text_color),
                "--public-muted-color": color(this.publicProfileStats.mutedColor, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_muted_color),
                "--public-border-color": color(this.publicProfileStats.borderColor, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_border_color),
                "--public-success-color": color(this.publicProfileStats.successColor, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_success_color),
                "--public-failure-color": color(this.publicProfileStats.failureColor, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_failure_color),
                "--public-warning-color": color(this.publicProfileStats.warningColor, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_warning_color),
                "--public-banner-overlay-color": color(this.publicProfileStats.bannerOverlayColor, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_banner_overlay_color),
                "--public-panel-opacity": `${Math.min(Math.max(Number(this.publicProfileStats.panelOpacity) || 94, 55), 100)}%`,
                "--public-block-opacity": `${Math.min(Math.max(Number(this.publicProfileStats.blockOpacity) || 88, 20), 100)}%`,
                "--public-background-dim": `${Math.min(Math.max(Number(this.publicProfileStats.backgroundDim) || 0, 0), 90)}%`,
                "--public-background-blur": `${Math.min(Math.max(Number(this.publicProfileStats.backgroundBlur) || 0, 0), 20)}px`,
                "--public-banner-height": `${Math.min(Math.max(Number(this.publicProfileStats.bannerHeight) || 160, 80), 320)}px`,
                "--public-banner-opacity": `${Math.min(Math.max(Number(this.publicProfileStats.bannerOpacity) || 0, 0), 100)}%`,
                "--public-banner-depth": `${Math.min(Math.max(Number(this.publicProfileStats.bannerDepth) || 360, 120), 900)}px`,
                "--public-card-radius": `${Math.min(Math.max(Number(this.publicProfileStats.cardRadius) || 0, 0), 20)}px`,
                "--public-content-width": `${Math.min(Math.max(Number(this.publicProfileStats.contentWidth) || 1120, 760), 1400)}px`,
                "--public-section-gap": `${Math.min(Math.max(Number(this.publicProfileStats.sectionGap) || 18, 8), 32)}px`,
            };
        },
        publicProfileCoverStyle() {
            const raw = String(this.publicProfileStats.backgroundUrl || "").replace(/["\\\n\r]/g, "");
            if (!raw) return {};
            return { backgroundImage: `linear-gradient(90deg, color-mix(in srgb, var(--public-banner-overlay-color) 42%, transparent), color-mix(in srgb, var(--public-banner-overlay-color) 10%, transparent)), url("${raw}")` };
        },
        publicProfileShellStyle() {
            const raw = String(this.publicProfileStats.backgroundUrl || "").replace(/["\\\n\r]/g, "");
            if (!this.publicProfileStats.showBanner || !raw) return {};
            return {
                "--public-cover-background": `linear-gradient(180deg, color-mix(in srgb, var(--public-banner-overlay-color) 34%, transparent), color-mix(in srgb, var(--public-panel-color) 82%, transparent)), url("${raw}")`,
            };
        },
        publicProfilePageBackgroundStyle() {
            const raw = String(this.publicProfileStats.pageBackgroundUrl || "").replace(/["\\\n\r]/g, "");
            const color = /^#[0-9a-fA-F]{6}$/.test(this.publicProfileStats.pageBackgroundColor || "")
                ? this.publicProfileStats.pageBackgroundColor
                : PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_page_background_color;
            const style = { backgroundColor: color };
            if (raw) {
                const dim = Math.min(Math.max(Number(this.publicProfileStats.backgroundDim) || 0, 0), 90);
                const strongDim = Math.min(dim + 18, 96);
                style.backgroundImage = `linear-gradient(180deg, color-mix(in srgb, var(--public-page-color) ${dim}%, transparent), color-mix(in srgb, var(--public-page-color) ${strongDim}%, transparent)), url("${raw}")`;
                style.filter = `blur(var(--public-background-blur))`;
                style.transform = this.publicProfileStats.backgroundBlur ? "scale(1.03)" : "none";
            }
            return style;
        },
        publicProfileOutcomeBreakdown() {
            const stats = this.publicProfileStats;
            const disqualified = Math.max(Number(stats.disqualified) || 0, 0);
            const abandoned = Math.max(Number(stats.abandoned) || 0, 0);
            const failedOnly = Math.max(Number(stats.failed) || 0, 0);
            const items = [
                { key: "pass", label: "Passed", count: Number(stats.passed) || 0 },
                { key: "fail", label: "Failed", count: failedOnly },
                { key: "dq", label: "Disqualified", count: disqualified },
                { key: "abandoned", label: "Abandoned", count: abandoned },
            ];
            const total = Math.max(items.reduce((sum, item) => sum + item.count, 0), 1);
            return items.map((item) => ({
                ...item,
                percent: Math.round((item.count / total) * 100),
                width: item.count ? Math.max(4, Math.round((item.count / total) * 100)) : 0,
            }));
        },
        publicProfileTopicRows() {
            return this.publicProfileStats.topicStats.slice(0, 6).map((item) => {
                const attempts = Math.max(Number(item.attempts) || 0, 0);
                const passed = Math.max(Number(item.passed) || 0, 0);
                const passRate = attempts ? Math.round((passed / attempts) * 100) : 0;
                const avg = Math.round(Number(item.avg_score_percent) || 0);
                return {
                    topic: item.topic_name || "General",
                    attempts,
                    passRate,
                    avg,
                    best: Math.round(Number(item.best_score_percent) || 0),
                    latest: Math.round(Number(item.latest_score_percent) || 0),
                    lastAt: item.last_attempt_at || "",
                    width: Math.max(4, Math.min(100, avg)),
                };
            });
        },
        publicProfileRecentRows() {
            return this.publicProfileStats.recentResults.slice(0, this.publicProfileStats.recentAttemptsLimit).map((item) => ({
                topic: item.topic_name || "General",
                level: item.level_name || "Assessment",
                score: Math.round(Number(item.success_percent) || 0),
                passed: Boolean(item.passed),
                disqualified: Boolean(item.disqualified),
                abandoned: Boolean(item.abandoned),
                endedAt: item.ended_at || "",
            }));
        },
        publicProfileWeeklyRows() {
            const formatter = new Intl.DateTimeFormat(undefined, { weekday: "short" });
            const rows = this.publicProfileStats.weeklyActivity.map((item) => {
                const date = new Date(`${item.date}T00:00:00`);
                const attempts = Number(item.attempts) || 0;
                const avg = Math.round(Number(item.avg_score_percent) || 0);
                return {
                    date: item.date,
                    label: Number.isNaN(date.getTime()) ? item.date : formatter.format(date),
                    attempts,
                    avg,
                    passed: Number(item.passed) || 0,
                    failed: Number(item.failed) || 0,
                    disqualified: Number(item.disqualified) || 0,
                };
            });
            const maxAttempts = Math.max(...rows.map((item) => item.attempts), 1);
            return rows.map((item) => ({
                ...item,
                height: item.attempts ? Math.max(16, Math.round((item.attempts / maxAttempts) * 100)) : 8,
            }));
        },
        publicProfileAwardMix() {
            const awards = this.publicProfileStats.awards || [];
            const badges = awards.filter((award) => award.award_type !== "certificate").length;
            const certificates = awards.filter((award) => award.award_type === "certificate").length;
            return { badges, certificates, total: awards.length };
        },
        publicProfileSectionBlocks() {
            const visibleByKey = {
                score: this.publicProfileStats.showScore,
                outcomes: this.publicProfileStats.showOutcomes,
                totals: this.publicProfileStats.showTotals,
                topics: this.publicProfileStats.showTopics,
                weekly: this.publicProfileStats.showWeekly,
                recent: this.publicProfileStats.showRecent,
                achievements: this.publicProfileStats.showPublicAwards,
            };
            return this.normalizedPublicProfileSectionKeys(this.publicProfileStats.sectionOrder)
                .map((key) => PUBLIC_PROFILE_SECTION_DEFS.find((item) => item.key === key))
                .filter(Boolean)
                .filter((item) => visibleByKey[item.key] !== false)
                .map((item) => ({
                    ...item,
                    layout: this.publicProfileSectionLayout(item.key, this.publicProfileStats.sectionLayout),
                }));
        },
        publicProfileSectionOptions() {
            return PUBLIC_PROFILE_SECTION_DEFS;
        },
        publicProfileSectionWidthOptions() {
            return PUBLIC_PROFILE_SECTION_WIDTH_OPTIONS;
        },
        publicProfileSectionDensityOptions() {
            return PUBLIC_PROFILE_SECTION_DENSITY_OPTIONS;
        },
        publicProfileSectionAlignOptions() {
            return PUBLIC_PROFILE_SECTION_ALIGN_OPTIONS;
        },
        settingsColorControls() {
            return [
                { field: "public_profile_accent_color", label: "Accent" },
                { field: "public_profile_page_background_color", label: "Page" },
                { field: "public_profile_panel_color", label: "Panel" },
                { field: "public_profile_text_color", label: "Text" },
                { field: "public_profile_muted_color", label: "Muted" },
                { field: "public_profile_border_color", label: "Border" },
                { field: "public_profile_success_color", label: "Pass" },
                { field: "public_profile_failure_color", label: "Fail" },
                { field: "public_profile_warning_color", label: "Warn" },
                { field: "public_profile_banner_overlay_color", label: "Banner shade" },
            ];
        },
        settingsPrimaryColorControls() {
            return this.settingsColorControls.slice(0, 4);
        },
        settingsAdvancedColorControls() {
            return this.settingsColorControls.slice(4);
        },
        settingsCosmeticControls() {
            return [
                { field: "public_profile_panel_opacity", label: "Panel opacity", min: 55, max: 100, suffix: "%" },
                { field: "public_profile_block_opacity", label: "Block opacity", min: 20, max: 100, suffix: "%" },
                { field: "public_profile_background_dim", label: "Background dim", min: 0, max: 90, suffix: "%" },
                { field: "public_profile_background_blur", label: "Background blur", min: 0, max: 20, suffix: "px" },
                { field: "public_profile_banner_height", label: "Banner height", min: 80, max: 320, suffix: "px" },
                { field: "public_profile_banner_opacity", label: "Banner opacity", min: 0, max: 100, suffix: "%" },
                { field: "public_profile_banner_depth", label: "Banner depth", min: 120, max: 900, suffix: "px" },
                { field: "public_profile_card_radius", label: "Corner radius", min: 0, max: 20, suffix: "px" },
                { field: "public_profile_content_width", label: "Content width", min: 760, max: 1400, suffix: "px" },
                { field: "public_profile_section_gap", label: "Section gap", min: 8, max: 32, suffix: "px" },
            ];
        },
        settingsPrimaryLayoutControls() {
            const primary = new Set([
                "public_profile_content_width",
                "public_profile_section_gap",
                "public_profile_banner_height",
                "public_profile_banner_depth",
                "public_profile_card_radius",
            ]);
            return this.settingsCosmeticControls.filter((item) => primary.has(item.field));
        },
        settingsAdvancedLayoutControls() {
            const primary = new Set(this.settingsPrimaryLayoutControls.map((item) => item.field));
            return this.settingsCosmeticControls.filter((item) => !primary.has(item.field));
        },
        settingsAnimationOptions() {
            return PUBLIC_PROFILE_ANIMATION_OPTIONS;
        },
        settingsPreviewThemeStyle() {
            const form = this.settings.form || {};
            const color = (value, fallback) => /^#[0-9a-fA-F]{6}$/.test(value || "") ? value : fallback;
            const number = (field, fallback, min, max) => Math.min(Math.max(Number(form[field]) || fallback, min), max);
            return {
                "--settings-preview-accent": color(form.public_profile_accent_color, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_accent_color),
                "--settings-preview-page": color(form.public_profile_page_background_color, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_page_background_color),
                "--settings-preview-panel": color(form.public_profile_panel_color, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_panel_color),
                "--settings-preview-text": color(form.public_profile_text_color, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_text_color),
                "--settings-preview-muted": color(form.public_profile_muted_color, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_muted_color),
                "--settings-preview-border": color(form.public_profile_border_color, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_border_color),
                "--settings-preview-success": color(form.public_profile_success_color, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_success_color),
                "--settings-preview-failure": color(form.public_profile_failure_color, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_failure_color),
                "--settings-preview-warning": color(form.public_profile_warning_color, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_warning_color),
                "--settings-preview-overlay": color(form.public_profile_banner_overlay_color, PUBLIC_PROFILE_COLOR_DEFAULTS.public_profile_banner_overlay_color),
                "--settings-preview-panel-opacity": `${number("public_profile_panel_opacity", 94, 55, 100)}%`,
                "--settings-preview-block-opacity": `${number("public_profile_block_opacity", 88, 20, 100)}%`,
                "--settings-preview-banner-opacity": `${number("public_profile_banner_opacity", 58, 0, 100)}%`,
                "--settings-preview-banner-depth": `${Math.round(number("public_profile_banner_depth", 360, 120, 900) * 0.28)}px`,
                "--settings-preview-radius": `${number("public_profile_card_radius", 8, 0, 20)}px`,
                "--settings-preview-gap": `${number("public_profile_section_gap", 18, 8, 32) / 2}px`,
            };
        },
        settingsPreviewCoverStyle() {
            const raw = String(this.settings.form.public_profile_background_url || "").replace(/["\\\n\r]/g, "");
            if (!raw) return {};
            return {
                "--settings-preview-cover-background": `linear-gradient(180deg, color-mix(in srgb, var(--settings-preview-overlay) 34%, transparent), color-mix(in srgb, var(--settings-preview-panel) 82%, transparent)), url("${raw}")`,
            };
        },
        settingsPreviewPageBackgroundStyle() {
            const raw = String(this.settings.form.public_profile_page_background_url || "").replace(/["\\\n\r]/g, "");
            if (!raw) return {};
            const dim = Math.min(Math.max(Number(this.settings.form.public_profile_background_dim) || 0, 0), 90);
            const strongDim = Math.min(dim + 18, 96);
            return {
                backgroundImage: `linear-gradient(180deg, color-mix(in srgb, var(--settings-preview-page) ${dim}%, transparent), color-mix(in srgb, var(--settings-preview-page) ${strongDim}%, transparent)), url("${raw}")`,
            };
        },
        settingsPreviewVisibleSections() {
            return this.settingsPublicProfileSectionItems
                .filter((item) => this.settings.form[item.flag] !== false)
                .slice(0, 4);
        },
        settingsPreviewSectionCards() {
            const stats = this.profileStats || {};
            const values = {
                score: {
                    metric: `${Number(stats.averageScore || 0).toFixed(0)}%`,
                    caption: "avg",
                },
                outcomes: {
                    metric: String(Number(stats.testsDone || 0)),
                    caption: "attempts",
                },
                totals: {
                    metric: `${Number(stats.successRate || 0).toFixed(0)}%`,
                    caption: "pass rate",
                },
                topics: {
                    metric: String(this.profileTopicStats.length || 0),
                    caption: "topics",
                },
                weekly: {
                    metric: "7",
                    caption: "days",
                },
                recent: {
                    metric: String(this.publicProfileRecentAttemptsLimit(this.settings.form.public_profile_recent_attempts_limit)),
                    caption: "shown",
                },
                achievements: {
                    metric: stats.showPublicAwards ? "On" : "Off",
                    caption: "awards",
                },
            };
            return this.settingsPublicProfileSectionItems.map((item, index) => ({
                ...item,
                index,
                visible: this.settings.form[item.flag] !== false,
                layout: this.publicProfileSectionLayout(item.key, this.settings.form.public_profile_section_layout),
                metric: values[item.key]?.metric || String(index + 1),
                caption: values[item.key]?.caption || "section",
            }));
        },
        settingsPublicProfileSectionItems() {
            return this.normalizedPublicProfileSectionKeys(this.settings.form.public_profile_section_order)
                .map((key) => PUBLIC_PROFILE_SECTION_DEFS.find((item) => item.key === key))
                .filter(Boolean);
        },
        settingsSelectedProfileSection() {
            const selected = String(this.settings.selected_profile_section_key || "").trim();
            const items = this.settingsPublicProfileSectionItems;
            return items.find((item) => item.key === selected) || items[0] || null;
        },
        settingsSelectedProfileSectionLayout() {
            const key = this.settingsSelectedProfileSection?.key || "score";
            return this.publicProfileSectionLayout(key, this.settings.form.public_profile_section_layout);
        },
        profileTopicStats() {
            const byTopic = new Map();
            for (const result of this.profile?.my_results || []) {
                const topic = result.topic_name || "General";
                if (!byTopic.has(topic)) {
                    byTopic.set(topic, {
                        topic,
                        attempts: 0,
                        passed: 0,
                        failed: 0,
                        disqualified: 0,
                        best: 0,
                        scoreTotal: 0,
                        latestScore: 0,
                        lastAt: "",
                    });
                }
                const item = byTopic.get(topic);
                const score = Number(result.success_percent) || 0;
                item.attempts += 1;
                item.scoreTotal += score;
                item.best = Math.max(item.best, Math.round(score));
                if (!item.lastAt || new Date(result.ended_at).getTime() > new Date(item.lastAt).getTime()) {
                    item.lastAt = result.ended_at || "";
                    item.latestScore = Math.round(score);
                }
                if (result.disqualified) item.disqualified += 1;
                else if (result.passed) item.passed += 1;
                else item.failed += 1;
            }
            return Array.from(byTopic.values())
                .map((item) => ({
                    ...item,
                    avgScore: item.attempts ? Math.round(item.scoreTotal / item.attempts) : 0,
                    passRate: item.attempts ? Math.round((item.passed / item.attempts) * 100) : 0,
                }))
                .sort((a, b) => b.attempts - a.attempts || a.topic.localeCompare(b.topic));
        },
        profileResultsChronological() {
            return (this.profile?.my_results || [])
                .filter((item) => item?.ended_at)
                .slice()
                .sort((a, b) => new Date(a.ended_at).getTime() - new Date(b.ended_at).getTime());
        },
        profileRecentResults() {
            return this.profileResultsChronological.slice().reverse();
        },
        profileTrendRangeOptions() {
            return [
                { key: "7d", label: "7d", title: "Last 7 days" },
                { key: "30d", label: "30d", title: "Last 30 days" },
                { key: "10a", label: "10 attempts", title: "Last 10 attempts" },
                { key: "all", label: "All", title: "All results" },
            ];
        },
        profileTrendRangeLabel() {
            const selected = this.profileTrendRangeOptions.find((item) => item.key === this.profileTrendRange);
            return selected?.title || "Last 7 days";
        },
        profileTrendRecentResults() {
            return this.profileTrendWindow.slice().reverse();
        },
        profileWeekSummary() {
            const dayKey = (date) => [
                date.getFullYear(),
                String(date.getMonth() + 1).padStart(2, "0"),
                String(date.getDate()).padStart(2, "0"),
            ].join("-");
            const now = new Date();
            const currentStart = new Date(now);
            currentStart.setDate(now.getDate() - 6);
            currentStart.setHours(0, 0, 0, 0);
            const previousStart = new Date(currentStart);
            previousStart.setDate(currentStart.getDate() - 7);

            const current = [];
            const previous = [];
            const activeDays = new Set();
            for (const item of this.profileResultsChronological) {
                const ended = new Date(item.ended_at);
                if (Number.isNaN(ended.getTime())) continue;
                if (ended >= currentStart) {
                    current.push(item);
                    activeDays.add(dayKey(ended));
                } else if (ended >= previousStart && ended < currentStart) {
                    previous.push(item);
                }
            }

            const average = (items) => {
                if (!items.length) return 0;
                return Math.round(items.reduce((sum, item) => sum + (Number(item.success_percent) || 0), 0) / items.length);
            };
            const avgScore = average(current);
            const previousAvg = average(previous);
            const delta = avgScore - previousAvg;
            return {
                attempts: current.length,
                passed: current.filter((item) => item.passed && !item.disqualified && !item.abandoned).length,
                failed: current.filter((item) => !item.passed && !item.disqualified && !item.abandoned).length,
                disqualified: current.filter((item) => item.disqualified).length,
                abandoned: current.filter((item) => item.abandoned).length,
                avgScore,
                previousAvg,
                delta,
                activeDays: activeDays.size,
                deltaLabel: `${delta >= 0 ? "+" : ""}${delta}%`,
            };
        },
        profileWeeklyChart() {
            const dayKey = (date) => [
                date.getFullYear(),
                String(date.getMonth() + 1).padStart(2, "0"),
                String(date.getDate()).padStart(2, "0"),
            ].join("-");
            const now = new Date();
            const dayFormatter = new Intl.DateTimeFormat(undefined, { weekday: "short" });
            const buckets = [];
            for (let offset = 6; offset >= 0; offset -= 1) {
                const date = new Date(now);
                date.setDate(now.getDate() - offset);
                const key = dayKey(date);
                buckets.push({
                    key,
                    label: dayFormatter.format(date),
                    attempts: 0,
                    scoreTotal: 0,
                    passed: 0,
                    failed: 0,
                    disqualified: 0,
                    abandoned: 0,
                    isToday: offset === 0,
                });
            }
            const byKey = new Map(buckets.map((day) => [day.key, day]));
            for (const item of this.profileResultsChronological) {
                if (!item?.ended_at) continue;
                const key = dayKey(new Date(item.ended_at));
                const bucket = byKey.get(key);
                if (!bucket) continue;
                bucket.attempts += 1;
                bucket.scoreTotal += Number(item.success_percent) || 0;
                if (item.abandoned) bucket.abandoned += 1;
                else if (item.disqualified) bucket.disqualified += 1;
                else if (item.passed) bucket.passed += 1;
                else bucket.failed += 1;
            }
            const maxAttempts = Math.max(...buckets.map((day) => day.attempts), 1);
            return buckets.map((day) => {
                const avgScore = day.attempts ? Math.round(day.scoreTotal / day.attempts) : 0;
                const width = day.attempts ? Math.max(8, Math.round((day.attempts / maxAttempts) * 100)) : 0;
                return {
                    ...day,
                    avgScore,
                    width,
                    height: day.attempts ? Math.max(18, Math.round((day.attempts / maxAttempts) * 100)) : 8,
                };
            });
        },
        profileTrendChart() {
            const plotTop = 8;
            const plotBottom = 92;
            const plotHeight = plotBottom - plotTop;
            const linePathFor = (items) => items.map((item, index) => `${index ? "L" : "M"} ${item.x} ${item.y}`).join(" ");
            const pointsSource = this.profileTrendWindow;
            const cleanPercent = (value) => Math.max(0, Math.min(100, Number(value) || 0));
            const passingPercentFor = (item) => {
                const value = Number(item?.passing_percent);
                return Number.isFinite(value) && value > 0 ? cleanPercent(value) : null;
            };
            const scores = pointsSource.map((item) => cleanPercent(item.success_percent));
            const thresholds = pointsSource
                .map((item) => passingPercentFor(item))
                .filter((value) => value !== null);
            const domainValues = scores.concat(thresholds);
            const rawMin = domainValues.length ? Math.min(...domainValues) : 0;
            const rawMax = domainValues.length ? Math.max(...domainValues) : 100;
            const rawSpread = rawMax - rawMin;
            const padding = rawSpread < 18 ? 10 : Math.ceil(rawSpread * 0.1);
            let domainMin = Math.max(0, Math.floor((rawMin - padding) / 5) * 5);
            let domainMax = Math.min(100, Math.ceil((rawMax + padding) / 5) * 5);
            if (domainMax - domainMin < 20) {
                domainMax = Math.min(100, domainMin + 20);
                if (domainMax - domainMin < 20) domainMin = Math.max(0, domainMax - 20);
            }
            const yForScore = (value) => {
                const safeValue = Math.max(domainMin, Math.min(domainMax, Number(value) || 0));
                const ratio = (domainMax - safeValue) / Math.max(domainMax - domainMin, 1);
                return Math.round(plotTop + ratio * plotHeight);
            };
            const tickValues = [domainMax, Math.round((domainMax + domainMin) / 2), domainMin];
            const ticks = tickValues.map((value) => ({ value, label: `${value}`, y: yForScore(value) }));
            const verticalTicks = [4, 27, 50, 73, 96];
            const averageScore = pointsSource.length
                ? Math.round(pointsSource.reduce((sum, item) => sum + (Number(item.success_percent) || 0), 0) / pointsSource.length)
                : 0;
            const averageY = yForScore(averageScore);
            if (!pointsSource.length) {
                return {
                    linePath: "M 4 92 L 96 92",
                    nodes: [],
                    ticks,
                    verticalTicks,
                    averageY,
                    showAverage: false,
                    thresholdPath: "",
                    showThreshold: false,
                    thresholdLabel: "",
                    thresholdLabelY: 0,
                };
            }
            const lastIndex = Math.max(pointsSource.length - 1, 1);
            const nodes = pointsSource.map((item, index) => {
                const score = cleanPercent(item.success_percent);
                const threshold = passingPercentFor(item);
                const x = pointsSource.length === 1 ? 50 : Math.round(4 + (index / lastIndex) * 92);
                const y = yForScore(score);
                return {
                    x,
                    y,
                    score: Math.round(score),
                    threshold: threshold === null ? null : Math.round(threshold),
                    date: item.ended_at,
                    topic: item.topic_name || "General",
                    level: item.level_name || "Assessment",
                    status: item.disqualified ? "Disqualified" : (item.passed ? "Passed" : "Failed"),
                };
            });
            const linePath = nodes.length === 1
                ? `M ${nodes[0].x - 2} ${nodes[0].y} L ${nodes[0].x + 2} ${nodes[0].y}`
                : linePathFor(nodes);
            const thresholdNodes = nodes
                .filter((point) => point.threshold !== null)
                .map((point) => ({ x: point.x, y: yForScore(point.threshold), threshold: point.threshold }));
            const thresholdPath = thresholdNodes.length === 1
                ? `M ${thresholdNodes[0].x - 2} ${thresholdNodes[0].y} L ${thresholdNodes[0].x + 2} ${thresholdNodes[0].y}`
                : linePathFor(thresholdNodes);
            const latestThreshold = thresholdNodes.length ? thresholdNodes[thresholdNodes.length - 1] : null;
            return {
                linePath,
                nodes,
                ticks,
                verticalTicks,
                averageY,
                showAverage: pointsSource.length > 1,
                thresholdPath,
                showThreshold: thresholdNodes.length > 0,
                thresholdLabel: latestThreshold ? `Pass ${latestThreshold.threshold}%` : "",
                thresholdLabelY: latestThreshold ? latestThreshold.y : 0,
            };
        },
        profileTrendWindow() {
            const results = this.profileResultsChronological;
            if (this.profileTrendRange === "all") return results;
            if (this.profileTrendRange === "10a") return results.slice(-10);
            const daysByRange = { "7d": 7, "30d": 30 };
            const days = daysByRange[this.profileTrendRange] || 7;
            const cutoff = new Date();
            cutoff.setDate(cutoff.getDate() - (days - 1));
            cutoff.setHours(0, 0, 0, 0);
            return results.filter((item) => new Date(item.ended_at) >= cutoff);
        },
        profileTrendStats() {
            const attempts = this.profileTrendWindow;
            if (!attempts.length) {
                return {
                    latestScore: "-",
                    averageScore: "-",
                    medianScore: "-",
                    bestScore: "-",
                    deviationLabel: "-",
                    lowScore: "-",
                    rangeLabel: "-",
                    passingThresholdLabel: "-",
                    attempts: 0,
                    firstScore: "-",
                    change: 0,
                    changeLabel: "-",
                    spread: 0,
                };
            }
            const scores = attempts.map((item) => Math.round(Number(item.success_percent) || 0));
            const sortedScores = scores.slice().sort((a, b) => a - b);
            const latest = scores[scores.length - 1];
            const best = Math.max(...scores);
            const low = Math.min(...scores);
            const average = Math.round(scores.reduce((sum, score) => sum + score, 0) / scores.length);
            const middle = Math.floor(sortedScores.length / 2);
            const median = sortedScores.length % 2
                ? sortedScores[middle]
                : Math.round((sortedScores[middle - 1] + sortedScores[middle]) / 2);
            const variance = scores.reduce((sum, score) => sum + ((score - average) ** 2), 0) / scores.length;
            const deviation = Math.round(Math.sqrt(variance));
            const change = latest - scores[0];
            const spread = best - low;
            const thresholds = attempts
                .map((item) => Number(item.passing_percent))
                .filter((value) => Number.isFinite(value) && value > 0)
                .map((value) => Math.round(Math.max(0, Math.min(100, value))));
            const lowThreshold = thresholds.length ? Math.min(...thresholds) : 0;
            const highThreshold = thresholds.length ? Math.max(...thresholds) : 0;
            const passingThresholdLabel = thresholds.length
                ? (lowThreshold === highThreshold ? `${lowThreshold}%` : `${lowThreshold}-${highThreshold}%`)
                : "-";
            return {
                latestScore: `${latest}%`,
                averageScore: `${average}%`,
                medianScore: `${median}%`,
                bestScore: `${best}%`,
                deviationLabel: `+/-${deviation}%`,
                lowScore: `${low}%`,
                rangeLabel: `${low}-${best}%`,
                passingThresholdLabel,
                attempts: attempts.length,
                firstScore: `${scores[0]}%`,
                change,
                changeLabel: `${change >= 0 ? "+" : ""}${change}%`,
                spread,
            };
        },
        profileOutcomeBreakdown() {
            const results = this.profile?.my_results || [];
            const counts = [
                { key: "pass", label: "Passed", count: 0 },
                { key: "fail", label: "Failed", count: 0 },
                { key: "dq", label: "Disqualified", count: 0 },
                { key: "abandoned", label: "Abandoned", count: 0 },
            ];
            for (const item of results) {
                if (item.abandoned) counts[3].count += 1;
                else if (item.disqualified) counts[2].count += 1;
                else if (item.passed) counts[0].count += 1;
                else counts[1].count += 1;
            }
            const total = Math.max(counts.reduce((sum, item) => sum + item.count, 0), 1);
            return counts.map((item) => ({ ...item, percent: Math.round((item.count / total) * 100) }));
        },
        profileSkillMap() {
            return this.profileTopicStats.map((skill) => ({
                ...skill,
                width: Math.max(6, Math.min(100, skill.passRate)),
            }));
        },
        resultsModalPassRate() {
            const attempts = this.resultsModal.attempts || [];
            if (!attempts.length) return "0.00";
            const passed = attempts.filter((item) => item.passed).length;
            return ((passed / attempts.length) * 100).toFixed(2);
        },
        resultsModalBestScore() {
            const attempts = this.resultsModal.attempts || [];
            if (!attempts.length) return "-";
            const best = attempts.reduce((winner, item) => {
                const winnerTotal = this.scoreTotal(winner);
                const itemTotal = this.scoreTotal(item);
                return Number(item.score) / itemTotal > Number(winner.score) / winnerTotal ? item : winner;
            }, attempts[0]);
            return this.scoreLabel(best);
        },
        adminTestSubmitLabel() {
            return this.admin.testFormMode === "update" ? "Update Test" : "Create Test";
        },
        adminTestModalTitle() {
            return this.admin.testFormMode === "update" ? "Update Test" : "Create Test";
        },
        filteredAdminTestConfigs() {
            const items = this.admin.test_configs || [];
            const query = String(this.admin.testSearchQuery || "").trim().toLowerCase();
            const filters = this.admin.testFilters || {};
            const status = String(filters.status || "");
            const topicFilter = String(filters.topic || "");
            const durationMin = Number(filters.duration_min);
            const durationMax = Number(filters.duration_max);
            const passingMin = Number(filters.passing_min);
            const passingMax = Number(filters.passing_max);
            return items.filter((item) => {
                const topic = String(item.topic_name || "").toLowerCase();
                const level = String(item.level_name || "").toLowerCase();
                const duration = Number(item.duration_minutes) || 0;
                const passing = Number(item.passing_percent) || 0;
                if (query && !topic.includes(query) && !level.includes(query)) return false;
                if (status === "active" && !item.is_active) return false;
                if (status === "inactive" && item.is_active) return false;
                if (topicFilter && item.topic_name !== topicFilter) return false;
                if (filters.duration_min !== "" && !Number.isNaN(durationMin) && duration < durationMin) return false;
                if (filters.duration_max !== "" && !Number.isNaN(durationMax) && duration > durationMax) return false;
                if (filters.passing_min !== "" && !Number.isNaN(passingMin) && passing < passingMin) return false;
                if (filters.passing_max !== "" && !Number.isNaN(passingMax) && passing > passingMax) return false;
                return true;
            });
        },
        adminTestTopics() {
            const topics = new Set();
            for (const item of this.admin.test_configs || []) {
                if (item.topic_name) topics.add(item.topic_name);
            }
            return Array.from(topics).sort((a, b) => a.localeCompare(b));
        },
        filteredAdminUsers() {
            const users = this.admin.users || [];
            const query = String(this.admin.userSearchQuery || "").trim().toLowerCase();
            if (!query) return users;
            return users.filter((user) => {
                const username = String(user.username || "").toLowerCase();
                const email = String(user.email || "").toLowerCase();
                return username.includes(query) || email.includes(query);
            });
        },
        filteredAssignmentUsers() {
            const query = String(this.admin.assignmentUserSearch || "").trim().toLowerCase();
            const users = (this.admin.users || []).filter((user) => user.is_active !== false);
            if (!query) return users;
            return users.filter((user) => {
                const username = String(user.username || "").toLowerCase();
                const email = String(user.email || "").toLowerCase();
                return username.includes(query) || email.includes(query);
            });
        },
        selectedAssignmentUsers() {
            return this.usersByIds(this.admin.assignmentForm.user_ids || []);
        },
        filteredAssignmentGroups() {
            const query = String(this.admin.assignmentGroupSearch || "").trim().toLowerCase();
            const groups = this.admin.groups || [];
            if (!query) return groups;
            return groups.filter((group) => {
                const name = String(group.name || "").toLowerCase();
                const description = String(group.description || "").toLowerCase();
                return name.includes(query) || description.includes(query);
            });
        },
        selectedAssignmentGroups() {
            return this.groupsByIds(this.admin.assignmentForm.group_ids || []);
        },
        filteredCourseLaunchUsers() {
            const query = String(this.admin.courseLaunchUserSearch || "").trim().toLowerCase();
            const users = (this.admin.users || []).filter((user) => user.is_active !== false);
            if (!query) return users.slice(0, 12);
            return users.filter((user) => {
                const username = String(user.username || "").toLowerCase();
                const email = String(user.email || "").toLowerCase();
                return username.includes(query) || email.includes(query);
            });
        },
        selectedCourseLaunchUsers() {
            return this.usersByIds(this.admin.courseLaunchForm.user_ids || []);
        },
        filteredCourseLaunchGroups() {
            const query = String(this.admin.courseLaunchGroupSearch || "").trim().toLowerCase();
            const groups = this.admin.groups || [];
            if (!query) return groups.slice(0, 12);
            return groups.filter((group) => {
                const name = String(group.name || "").toLowerCase();
                const description = String(group.description || "").toLowerCase();
                return name.includes(query) || description.includes(query);
            });
        },
        selectedCourseLaunchGroups() {
            return this.groupsByIds(this.admin.courseLaunchForm.group_ids || []);
        },
        filteredGroupUsers() {
            const query = String(this.admin.groupUserSearch || "").trim().toLowerCase();
            const users = (this.admin.users || []).filter((user) => user.is_active !== false);
            if (!query) return users;
            return users.filter((user) => {
                const username = String(user.username || "").toLowerCase();
                const email = String(user.email || "").toLowerCase();
                return username.includes(query) || email.includes(query);
            });
        },
        selectedGroupUsers() {
            return this.usersByIds(this.admin.groupForm.user_ids || []);
        },
        filteredAdminCourses() {
            const courses = this.admin.courses || [];
            const query = String(this.admin.testSearchQuery || "").trim().toLowerCase();
            if (!query) return courses;
            return courses.filter((course) => {
                const title = String(course.title || "").toLowerCase();
                const summary = String(course.summary || "").toLowerCase();
                return title.includes(query) || summary.includes(query);
            });
        },
        activeAdminCourse() {
            if (!this.admin.courses.length) return null;
            const selectedId = Number(this.admin.selectedCourseId);
            if (!selectedId) return null;
            return this.admin.courses.find((item) => Number(item.id) === selectedId) || this.admin.courses[0];
        },
        activeAdminCourseChapters() {
            return this.activeAdminCourse?.chapters || [];
        },
        activeAdminCourseSections() {
            const sections = [];
            for (const chapter of this.activeAdminCourseChapters) {
                for (const section of chapter.sections || []) sections.push({ ...section, chapter_title: chapter.title });
            }
            return sections;
        },
        activeAdminCourseBlocks() {
            const blocks = [];
            for (const section of this.activeAdminCourseSections) {
                for (const block of section.blocks || []) blocks.push({ ...block, section_title: section.title, chapter_title: section.chapter_title });
            }
            return blocks;
        },
        activeAdminCoursePreviewBlock() {
            const blocks = this.activeAdminCourseBlocks;
            if (!blocks.length) return null;
            const selectedId = Number(this.admin.coursePreviewBlockId) || 0;
            return blocks.find((block) => Number(block.id) === selectedId) || blocks[0];
        },
        coursePreviewWorkbenchStyle() {
            const width = Math.min(Math.max(Number(this.admin.coursePreviewWidth) || 390, 300), 860);
            return { "--course-preview-width": `${width}px` };
        },
        activeAdminCourseFirstSectionId() {
            return Number(this.activeAdminCourseSections[0]?.id) || 0;
        },
        activeAdminTestConfig() {
            if (!this.admin.test_configs.length) return null;
            const selectedId = Number(this.admin.selectedTestConfigId);
            return this.admin.test_configs.find((item) => item.id === selectedId) || this.admin.test_configs[0];
        },
        activeAdminTestSections() {
            const target = this.activeAdminTestConfig;
            if (!target) return [];
            const targetId = Number(target.id);
            return (this.admin.sections || [])
                .filter((item) => Number(item.test_config_id) === targetId)
                .sort((a, b) => Number(a.position || 0) - Number(b.position || 0) || Number(a.id) - Number(b.id));
        },
        activeAdminUser() {
            if (!this.admin.users.length) return null;
            const selectedId = Number(this.admin.selectedUserId);
            return this.admin.users.find((item) => item.id === selectedId) || this.admin.users[0];
        },
        activeAdminUserRecord() {
            const attempts = this.admin.selectedUserStats?.attempts || [];
            const selectedId = Number(this.admin.selectedUserAttemptId);
            return attempts.find((item) => Number(item.id) === selectedId) || null;
        },
        activeAdminTestQuestions() {
            const target = this.activeAdminTestConfig;
            if (!target) return [];
            const targetId = Number(target.id);
            return (this.admin.questions || [])
                .filter((item) => Number(item.test_config_id) === targetId)
                .sort((a, b) => Number(a.section_id || 0) - Number(b.section_id || 0) || Number(a.id) - Number(b.id));
        },
        activeCourseAccessGrants() {
            const courseId = Number(this.activeAdminCourse?.id) || 0;
            return (this.admin.access.courseGrants || []).filter((grant) => Number(grant.scope_id) === courseId);
        },
        activeTestAccessGrants() {
            const testId = Number(this.activeAdminTestConfig?.id) || 0;
            return (this.admin.access.testGrants || []).filter((grant) => Number(grant.scope_id) === testId);
        },
        activeAccessTarget() {
            return this.admin.access.mode === "course" ? this.activeAdminCourse : this.activeAdminTestConfig;
        },
        activeAccessGrants() {
            return this.admin.access.mode === "course" ? this.activeCourseAccessGrants : this.activeTestAccessGrants;
        },
        activeAccessPermissionOptions() {
            return this.admin.access.mode === "course" ? this.courseGrantPermissionOptions : this.assessmentGrantPermissionOptions;
        },
        activeAccessForm() {
            return this.admin.access.mode === "course" ? this.admin.access.courseGrantForm : this.admin.access.testGrantForm;
        },
        activeAccessModalTitle() {
            const target = this.activeAccessTarget;
            if (this.admin.access.mode === "course") {
                return target?.title ? `Course Access: ${target.title}` : "Course Access";
            }
            const name = target ? `${target.topic_name} - ${target.level_name}` : "";
            return name ? `Assessment Access: ${name}` : "Assessment Access";
        },
        sortedAccessUsers() {
            return (this.admin.access.users || [])
                .filter((user) => user && user.is_active !== false && Number(user.id) !== Number(this.me?.id))
                .slice()
                .sort((a, b) => String(a.username || "").localeCompare(String(b.username || "")));
        },
        courseGrantPermissionOptions() {
            return [
                "course.view_admin",
                "course.edit",
                "course.submit_for_approval",
                "course.approve_publish",
                "course.publish",
                "course.view_results",
                "course.delete",
                "asset.upload",
                "access.manage",
            ];
        },
        assessmentGrantPermissionOptions() {
            return [
                "assessment.view_admin",
                "assessment.edit",
                "assessment.submit_for_approval",
                "assessment.approve_publish",
                "assessment.publish",
                "assessment.review_attempts",
                "assessment.grade",
                "assessment.view_results",
                "assessment.delete",
                "asset.upload",
                "access.manage",
            ];
        },
        selectedAdminQuestionCount() {
            return this.admin.selectedQuestionIds.length;
        },
        adminUserModalTitle() {
            return this.admin.userFormMode === "update" ? "Edit User" : "Add User";
        },
        adminUserSubmitLabel() {
            return this.admin.userFormMode === "update" ? "Save User" : "Create User";
        },
        sectionModalTitle() {
            return this.admin.sectionModalMode === "edit" ? "Edit Section" : "Add Section";
        },
        sectionSubmitLabel() {
            return this.admin.sectionModalMode === "edit" ? "Save Section" : "Create Section";
        },
        questionModalTitle() {
            return this.admin.questionModalMode === "edit" ? "Change Question" : "Add Question";
        },
        questionSubmitLabel() {
            return this.admin.questionModalMode === "edit" ? "Update Question" : "Create Question";
        },
    },
    watch: {
        view() {
            this.scheduleAdminSortableRefresh();
            this.scheduleSettingsSortableRefresh();
            this.syncRouteState();
            this.queueViewAnimation();
        },
        "admin.activeTab"() {
            this.scheduleAdminSortableRefresh();
            this.syncRouteState();
            if (!this.booting && this.view === "admin") this.queueViewAnimation();
        },
        "admin.selectedCourseId"() {
            this.scheduleAdminSortableRefresh();
            this.syncRouteState();
            if (!this.booting && this.view === "admin") this.queueViewAnimation();
        },
        "admin.selectedTestConfigId"() {
            this.scheduleAdminSortableRefresh();
            this.syncRouteState();
            if (!this.booting && this.view === "admin") this.queueViewAnimation();
        },
        "admin.selectedUserId"() {
            this.syncRouteState();
            if (!this.booting && this.view === "admin") this.queueViewAnimation();
        },
        "admin.selectedUserAttemptId"() {
            this.syncRouteState();
            if (!this.booting && this.view === "admin") this.animateAdminWorkspaceChange();
        },
        "admin.courseBuilderTab"() {
            this.syncRouteState();
            if (!this.booting && this.view === "admin") this.animateAdminWorkspaceChange();
        },
        "admin.coursePreviewBlockId"() {
            this.syncRouteState();
            if (!this.booting && this.view === "admin") this.animateAdminPreviewFocus();
        },
        "admin.catalogCollapsed"() {
            this.syncRouteState();
            if (!this.booting && this.view === "admin") this.queueViewAnimation();
        },
        "courseSession.mode"() {
            this.syncRouteState();
            if (!this.booting && this.view === "course") this.queueViewAnimation();
        },
        "courseSession.active_block_id"() {
            this.syncRouteState();
            if (!this.booting && this.view === "course") this.animateCourseBlockChange();
        },
        "admin.courseModalOpen"() {
            this.scheduleAdminSortableRefresh();
        },
        "admin.courseChapterCreateModalOpen"() {
            this.scheduleAdminSortableRefresh();
        },
        "admin.courseChapterModalOpen"() {
            this.scheduleAdminSortableRefresh();
        },
        "admin.courseSectionCreateModalOpen"() {
            this.scheduleAdminSortableRefresh();
        },
        "admin.courseSectionModalOpen"() {
            this.scheduleAdminSortableRefresh();
        },
        "admin.courseBlockModalOpen"() {
            this.scheduleAdminSortableRefresh();
        },
        profileTrendRange() {
            this.queueProfileMetricAnimation();
        },
        error(message) {
            if (message) this.pushNotification("error", message);
        },
        success(message) {
            if (message) this.pushNotification("success", message);
        },
    },
    methods: {
        publicProfileColorDefault(field) {
            return PUBLIC_PROFILE_COLOR_DEFAULTS[field] || "#000000";
        },
        publicProfileRecentAttemptsLimit(value) {
            const parsed = Number.parseInt(value, 10);
            if (!Number.isFinite(parsed)) return PUBLIC_PROFILE_RECENT_ATTEMPTS_DEFAULT;
            return Math.min(Math.max(parsed, 1), PUBLIC_PROFILE_RECENT_ATTEMPTS_MAX);
        },
        normalizedPublicProfileSectionKeys(value) {
            const allowed = new Set(PUBLIC_PROFILE_SECTION_DEFS.map((item) => item.key));
            const keys = [];
            for (const rawKey of String(value || PUBLIC_PROFILE_DEFAULT_SECTION_ORDER).split(",")) {
                const clean = rawKey.trim();
                const expanded = clean === "stats" ? PUBLIC_PROFILE_SCORE_SECTION_KEYS : [clean];
                for (const item of expanded) {
                    if (allowed.has(item) && !keys.includes(item)) keys.push(item);
                }
            }
            for (const item of PUBLIC_PROFILE_SECTION_DEFS) {
                if (!keys.includes(item.key)) keys.push(item.key);
            }
            return keys;
        },
        defaultPublicProfileSectionLayout(key) {
            const base = PUBLIC_PROFILE_SECTION_LAYOUT_DEFAULTS[key] || { width: "full", density: "normal", align: "stretch" };
            return { ...base };
        },
        normalizedPublicProfileSectionLayout(value) {
            let raw = value;
            if (typeof raw === "string") {
                try {
                    raw = raw ? JSON.parse(raw) : {};
                } catch (_err) {
                    raw = {};
                }
            }
            const widthValues = new Set(PUBLIC_PROFILE_SECTION_WIDTH_OPTIONS.map((item) => item.value));
            const densityValues = new Set(PUBLIC_PROFILE_SECTION_DENSITY_OPTIONS.map((item) => item.value));
            const alignValues = new Set(PUBLIC_PROFILE_SECTION_ALIGN_OPTIONS.map((item) => item.value));
            const output = {};
            for (const item of PUBLIC_PROFILE_SECTION_DEFS) {
                const defaults = this.defaultPublicProfileSectionLayout(item.key);
                let source = raw && typeof raw === "object" && raw[item.key] && typeof raw[item.key] === "object" ? raw[item.key] : {};
                if (
                    (!source || !Object.keys(source).length)
                    && PUBLIC_PROFILE_SCORE_SECTION_KEYS.includes(item.key)
                    && raw
                    && typeof raw === "object"
                    && raw.stats
                    && typeof raw.stats === "object"
                ) {
                    source = raw.stats;
                }
                const width = String(source.width || defaults.width).trim();
                const density = String(source.density || defaults.density).trim();
                const align = String(source.align || defaults.align).trim();
                output[item.key] = {
                    width: widthValues.has(width) ? width : defaults.width,
                    density: densityValues.has(density) ? density : defaults.density,
                    align: alignValues.has(align) ? align : defaults.align,
                };
            }
            return output;
        },
        serializePublicProfileSectionLayout(value) {
            return JSON.stringify(this.normalizedPublicProfileSectionLayout(value));
        },
        publicProfileSectionLayout(key, source) {
            const layout = this.normalizedPublicProfileSectionLayout(source);
            return layout[key] || this.defaultPublicProfileSectionLayout(key);
        },
        publicProfileSectionWidthOption(value) {
            return PUBLIC_PROFILE_SECTION_WIDTH_OPTIONS.find((item) => item.value === value) || PUBLIC_PROFILE_SECTION_WIDTH_OPTIONS[0];
        },
        publicProfileSectionDensityOption(value) {
            return PUBLIC_PROFILE_SECTION_DENSITY_OPTIONS.find((item) => item.value === value) || PUBLIC_PROFILE_SECTION_DENSITY_OPTIONS[1];
        },
        publicProfileSectionLayoutLabel(key) {
            const layout = this.publicProfileSectionLayout(key, this.settings.form.public_profile_section_layout);
            const width = this.publicProfileSectionWidthOption(layout.width).label;
            const density = this.publicProfileSectionDensityOption(layout.density).label;
            return `${width} / ${density}`;
        },
        publicProfileSectionFrameStyle(key, source = this.publicProfileStats.sectionLayout) {
            const layout = this.publicProfileSectionLayout(key, source);
            const width = this.publicProfileSectionWidthOption(layout.width);
            const density = this.publicProfileSectionDensityOption(layout.density);
            return {
                "--public-section-span": width.span,
                "--public-section-min-height": `${density.min}px`,
                "--public-section-panel-padding": `${density.padding}px`,
            };
        },
        publicProfileSectionFrameClass(key, source = this.publicProfileStats.sectionLayout) {
            const layout = this.publicProfileSectionLayout(key, source);
            return [`width-${layout.width}`, `density-${layout.density}`, `align-${layout.align}`];
        },
        settingsPreviewSectionStyle(key) {
            const layout = this.publicProfileSectionLayout(key, this.settings.form.public_profile_section_layout);
            const width = this.publicProfileSectionWidthOption(layout.width);
            const density = this.publicProfileSectionDensityOption(layout.density);
            return {
                "--settings-section-span": width.span,
                "--settings-section-min-height": `${Math.round(density.min * 0.42)}px`,
            };
        },
        selectSettingsProfileSection(key) {
            if (PUBLIC_PROFILE_SECTION_DEFS.some((item) => item.key === key)) {
                this.settings.selected_profile_section_key = key;
            }
        },
        toggleSettingsProfileSectionVisibility(item, event) {
            if (event) event.stopPropagation();
            if (!item?.flag) return;
            this.settings.form[item.flag] = this.settings.form[item.flag] === false;
            this.selectSettingsProfileSection(item.key);
            this.scheduleSettingsSortableRefresh();
        },
        updatePublicProfileSectionLayout(key, field, value) {
            if (!PUBLIC_PROFILE_SECTION_DEFS.some((item) => item.key === key)) return;
            const layout = this.normalizedPublicProfileSectionLayout(this.settings.form.public_profile_section_layout);
            const current = layout[key] || this.defaultPublicProfileSectionLayout(key);
            layout[key] = { ...current, [field]: value };
            this.settings.form.public_profile_section_layout = this.normalizedPublicProfileSectionLayout(layout);
            this.selectSettingsProfileSection(key);
        },
        resetPublicProfileColors() {
            Object.assign(this.settings.form, PUBLIC_PROFILE_COLOR_DEFAULTS);
            this.success = "Profile colors reset to defaults.";
        },
        resetPublicProfileCosmetics() {
            Object.assign(this.settings.form, PUBLIC_PROFILE_COSMETIC_DEFAULTS);
            this.settings.form.public_profile_section_layout = this.normalizedPublicProfileSectionLayout(PUBLIC_PROFILE_SECTION_LAYOUT_DEFAULTS);
            this.success = "Profile cosmetics reset to defaults.";
        },
        movePublicProfileSection(key, direction) {
            const keys = this.normalizedPublicProfileSectionKeys(this.settings.form.public_profile_section_order);
            const index = keys.indexOf(key);
            const nextIndex = index + direction;
            if (index < 0 || nextIndex < 0 || nextIndex >= keys.length) return;
            const [item] = keys.splice(index, 1);
            keys.splice(nextIndex, 0, item);
            this.settings.form.public_profile_section_order = keys.join(",");
        },
        accountSettingsForm(settings = {}, previous = {}) {
            const sectionVisible = (field) => (settings[field] ?? settings.public_profile_show_stats) !== false;
            const numberValue = (field) => {
                const raw = settings[field] ?? PUBLIC_PROFILE_COSMETIC_DEFAULTS[field];
                const value = Number(raw);
                return Number.isFinite(value) ? value : PUBLIC_PROFILE_COSMETIC_DEFAULTS[field];
            };
            return {
                profile_public: Boolean(settings.profile_public),
                profile_picture_url: settings.profile_picture_url || "",
                profile_picture_file_name: previous.profile_picture_file_name || "",
                show_public_awards: Boolean(settings.show_public_awards),
                public_profile_headline: settings.public_profile_headline || "",
                public_profile_bio: settings.public_profile_bio || "",
                public_profile_background_url: settings.public_profile_background_url || "",
                public_profile_background_file_name: previous.public_profile_background_file_name || "",
                public_profile_page_background_url: settings.public_profile_page_background_url || "",
                public_profile_page_background_file_name: previous.public_profile_page_background_file_name || "",
                ...Object.fromEntries(Object.keys(PUBLIC_PROFILE_COLOR_DEFAULTS).map((field) => [
                    field,
                    settings[field] || PUBLIC_PROFILE_COLOR_DEFAULTS[field],
                ])),
                public_profile_panel_opacity: numberValue("public_profile_panel_opacity"),
                public_profile_block_opacity: numberValue("public_profile_block_opacity"),
                public_profile_background_dim: numberValue("public_profile_background_dim"),
                public_profile_background_blur: numberValue("public_profile_background_blur"),
                public_profile_banner_height: numberValue("public_profile_banner_height"),
                public_profile_banner_opacity: numberValue("public_profile_banner_opacity"),
                public_profile_banner_depth: numberValue("public_profile_banner_depth"),
                public_profile_card_radius: numberValue("public_profile_card_radius"),
                public_profile_content_width: numberValue("public_profile_content_width"),
                public_profile_section_gap: numberValue("public_profile_section_gap"),
                public_profile_avatar_shape: settings.public_profile_avatar_shape || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_avatar_shape,
                public_profile_animation_style: settings.public_profile_animation_style || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_animation_style,
                public_profile_section_order: this.normalizedPublicProfileSectionKeys(settings.public_profile_section_order).join(","),
                public_profile_section_layout: this.normalizedPublicProfileSectionLayout(settings.public_profile_section_layout || previous.public_profile_section_layout),
                public_profile_show_avatar: settings.public_profile_show_avatar !== false,
                public_profile_show_banner: settings.public_profile_show_banner !== false,
                public_profile_show_bio: settings.public_profile_show_bio !== false,
                public_profile_show_stats: settings.public_profile_show_stats !== false,
                public_profile_show_score: sectionVisible("public_profile_show_score"),
                public_profile_show_outcomes: sectionVisible("public_profile_show_outcomes"),
                public_profile_show_totals: sectionVisible("public_profile_show_totals"),
                public_profile_show_topics: settings.public_profile_show_topics !== false,
                public_profile_show_recent: settings.public_profile_show_recent !== false,
                public_profile_recent_attempts_limit: this.publicProfileRecentAttemptsLimit(settings.public_profile_recent_attempts_limit),
                public_profile_show_weekly: settings.public_profile_show_weekly !== false,
                public_profile_show_email: Boolean(settings.public_profile_show_email),
                public_profile_show_role: settings.public_profile_show_role !== false,
            };
        },
        accountSettingsPayload() {
            const colorPayload = Object.fromEntries(Object.keys(PUBLIC_PROFILE_COLOR_DEFAULTS).map((field) => [
                field,
                String(this.settings.form[field] || "").trim(),
            ]));
            return {
                profile_public: Boolean(this.settings.form.profile_public),
                profile_picture_url: String(this.settings.form.profile_picture_url || "").trim(),
                show_public_awards: Boolean(this.settings.form.show_public_awards),
                public_profile_headline: String(this.settings.form.public_profile_headline || "").trim(),
                public_profile_bio: String(this.settings.form.public_profile_bio || "").trim(),
                public_profile_background_url: String(this.settings.form.public_profile_background_url || "").trim(),
                public_profile_page_background_url: String(this.settings.form.public_profile_page_background_url || "").trim(),
                ...colorPayload,
                public_profile_panel_opacity: Number(this.settings.form.public_profile_panel_opacity) || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_panel_opacity,
                public_profile_block_opacity: Number(this.settings.form.public_profile_block_opacity) || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_block_opacity,
                public_profile_background_dim: Number(this.settings.form.public_profile_background_dim) || 0,
                public_profile_background_blur: Number(this.settings.form.public_profile_background_blur) || 0,
                public_profile_banner_height: Number(this.settings.form.public_profile_banner_height) || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_banner_height,
                public_profile_banner_opacity: Number(this.settings.form.public_profile_banner_opacity) || 0,
                public_profile_banner_depth: Number(this.settings.form.public_profile_banner_depth) || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_banner_depth,
                public_profile_card_radius: Number(this.settings.form.public_profile_card_radius) || 0,
                public_profile_content_width: Number(this.settings.form.public_profile_content_width) || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_content_width,
                public_profile_section_gap: Number(this.settings.form.public_profile_section_gap) || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_section_gap,
                public_profile_avatar_shape: String(this.settings.form.public_profile_avatar_shape || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_avatar_shape),
                public_profile_animation_style: String(this.settings.form.public_profile_animation_style || PUBLIC_PROFILE_COSMETIC_DEFAULTS.public_profile_animation_style),
                public_profile_section_order: this.normalizedPublicProfileSectionKeys(this.settings.form.public_profile_section_order).join(","),
                public_profile_section_layout: this.serializePublicProfileSectionLayout(this.settings.form.public_profile_section_layout),
                public_profile_show_avatar: Boolean(this.settings.form.public_profile_show_avatar),
                public_profile_show_banner: Boolean(this.settings.form.public_profile_show_banner),
                public_profile_show_bio: Boolean(this.settings.form.public_profile_show_bio),
                public_profile_show_stats: Boolean(this.settings.form.public_profile_show_score || this.settings.form.public_profile_show_outcomes || this.settings.form.public_profile_show_totals),
                public_profile_show_score: Boolean(this.settings.form.public_profile_show_score),
                public_profile_show_outcomes: Boolean(this.settings.form.public_profile_show_outcomes),
                public_profile_show_totals: Boolean(this.settings.form.public_profile_show_totals),
                public_profile_show_topics: Boolean(this.settings.form.public_profile_show_topics),
                public_profile_show_recent: Boolean(this.settings.form.public_profile_show_recent),
                public_profile_recent_attempts_limit: this.publicProfileRecentAttemptsLimit(this.settings.form.public_profile_recent_attempts_limit),
                public_profile_show_weekly: Boolean(this.settings.form.public_profile_show_weekly),
                public_profile_show_email: Boolean(this.settings.form.public_profile_show_email),
                public_profile_show_role: Boolean(this.settings.form.public_profile_show_role),
            };
        },
        applyAccountSettingsToUser(user) {
            if (!user) return;
            Object.assign(user, {
                profile_public: this.settings.form.profile_public,
                profile_picture_url: this.settings.form.profile_picture_url,
                show_public_awards: this.settings.form.show_public_awards,
                public_profile_headline: this.settings.form.public_profile_headline,
                public_profile_bio: this.settings.form.public_profile_bio,
                public_profile_background_url: this.settings.form.public_profile_background_url,
                public_profile_page_background_url: this.settings.form.public_profile_page_background_url,
                ...Object.fromEntries(Object.keys(PUBLIC_PROFILE_COLOR_DEFAULTS).map((field) => [field, this.settings.form[field]])),
                ...Object.fromEntries(Object.keys(PUBLIC_PROFILE_COSMETIC_DEFAULTS).map((field) => [field, this.settings.form[field]])),
                public_profile_section_order: this.settings.form.public_profile_section_order,
                public_profile_section_layout: this.serializePublicProfileSectionLayout(this.settings.form.public_profile_section_layout),
                public_profile_show_avatar: this.settings.form.public_profile_show_avatar,
                public_profile_show_banner: this.settings.form.public_profile_show_banner,
                public_profile_show_bio: this.settings.form.public_profile_show_bio,
                public_profile_show_stats: Boolean(this.settings.form.public_profile_show_score || this.settings.form.public_profile_show_outcomes || this.settings.form.public_profile_show_totals),
                public_profile_show_score: this.settings.form.public_profile_show_score,
                public_profile_show_outcomes: this.settings.form.public_profile_show_outcomes,
                public_profile_show_totals: this.settings.form.public_profile_show_totals,
                public_profile_show_topics: this.settings.form.public_profile_show_topics,
                public_profile_show_recent: this.settings.form.public_profile_show_recent,
                public_profile_recent_attempts_limit: this.publicProfileRecentAttemptsLimit(this.settings.form.public_profile_recent_attempts_limit),
                public_profile_show_weekly: this.settings.form.public_profile_show_weekly,
                public_profile_show_email: this.settings.form.public_profile_show_email,
                public_profile_show_role: this.settings.form.public_profile_show_role,
            });
        },
        pushNotification(type, message) {
            const text = String(message || "").trim();
            if (!text) return;
            const id = ++this.notificationSeq;
            while (this.notifications.length >= 4) {
                const removed = this.notifications.shift();
                if (removed?.id) this.clearNotificationTimer(removed.id);
            }
            this.notifications.push({ id, type, message: text });
            this.$nextTick(() => this.animateNotification(id, type));
            this.notificationTimers[id] = window.setTimeout(() => {
                this.dismissNotification(id);
            }, 5000);
        },
        clearNotificationTimer(id) {
            const timer = this.notificationTimers[id];
            if (timer) window.clearTimeout(timer);
            delete this.notificationTimers[id];
        },
        dismissNotification(id) {
            this.clearNotificationTimer(id);
            this.notifications = this.notifications.filter((notice) => notice.id !== id);
        },
        clearAllNotificationTimers() {
            Object.keys(this.notificationTimers).forEach((id) => this.clearNotificationTimer(id));
        },
        registerGsapPlugins() {
            if (typeof window === "undefined" || !window.gsap || window.__learningGsapRegistered) return;
            const plugins = [];
            if (window.Flip) plugins.push(window.Flip);
            if (window.Draggable) plugins.push(window.Draggable);
            if (plugins.length) {
                try {
                    window.gsap.registerPlugin(...plugins);
                    window.__learningGsapRegistered = true;
                } catch (_err) {
                    window.__learningGsapRegistered = false;
                }
            }
        },
        motionEnabled() {
            return Boolean(typeof window !== "undefined" && window.gsap && !this.prefersReducedMotion());
        },
        initMotionSystem() {
            if (typeof window === "undefined" || typeof document === "undefined") return;
            this.registerGsapPlugins();
            document.documentElement.classList.toggle("motion-enhanced", this.motionEnabled());
            this.destroyMotionSystem();
            const pointerDown = (event) => this.handleMotionPointerDown(event);
            const click = (event) => this.handleMotionClick(event);
            const pointerOver = (event) => this.handleMotionPointerOver(event);
            const pointerOut = (event) => this.handleMotionPointerOut(event);
            document.addEventListener("pointerdown", pointerDown, true);
            document.addEventListener("click", click, true);
            document.addEventListener("pointerover", pointerOver, true);
            document.addEventListener("pointerout", pointerOut, true);
            this._motionCleanup = [
                () => document.removeEventListener("pointerdown", pointerDown, true),
                () => document.removeEventListener("click", click, true),
                () => document.removeEventListener("pointerover", pointerOver, true),
                () => document.removeEventListener("pointerout", pointerOut, true),
            ];
        },
        destroyMotionSystem() {
            if (this._viewMotionFrame) {
                window.cancelAnimationFrame(this._viewMotionFrame);
                this._viewMotionFrame = 0;
            }
            if (this._profileMotionFrame) {
                window.cancelAnimationFrame(this._profileMotionFrame);
                this._profileMotionFrame = 0;
            }
            if (Array.isArray(this._motionCleanup)) {
                this._motionCleanup.forEach((cleanup) => cleanup());
            }
            this._motionCleanup = [];
            this.killGsapDraggables();
            const layer = typeof document !== "undefined" ? document.querySelector(".action-burst-layer") : null;
            if (layer) layer.remove();
        },
        isAdminSurface(target) {
            return Boolean(target?.closest?.(".admin-main, .admin-modal-backdrop, .admin-content, .admin-sidebar, .admin-catalog"));
        },
        motionDomRoot() {
            if (this.$el && typeof this.$el.querySelectorAll === "function") return this.$el;
            return document.getElementById("app") || document;
        },
        motionTargetFromEvent(event, mode = "action") {
            const source = event?.target;
            if (!source || typeof source.closest !== "function") return null;
            const selector = mode === "hover"
                ? ".course-card, .test-card, .course-outline-block:not(.locked), .assignment-row:not(.assignment-review-row), .test-option-choice, .profile-score-ring, .profile-skill-row, .profile-outcome-row, .profile-trend-stat-grid > div, .profile-week-bar, .profile-trend-timeline-item, .achievement-row, .trend-dot, .public-score-panel, .public-outcome-panel, .public-topic-row, .public-week-column, .public-recent-row"
                : "button, a, .course-card, .test-card, .course-outline-block:not(.locked), .course-content-toggle, .assignment-row, .test-option-choice";
            const target = source.closest(selector);
            const root = this.motionDomRoot();
            if (!target || (typeof root.contains === "function" && !root.contains(target))) return null;
            if (this.isAdminSurface(target)) return null;
            if (target.closest(".course-drag-handle, .chapter-drag-handle, .section-drag-handle, .course-block-drag-handle, .admin-section-drag-handle")) return null;
            if (!target.matches(".test-option-choice") && target.closest("input, textarea, select, label, video, audio")) return null;
            if (target.matches("button:disabled, [aria-disabled='true']")) return null;
            return target;
        },
        handleMotionPointerDown(event) {
            if (!this.motionEnabled()) return;
            if (event.pointerType === "mouse" && event.button !== 0) return;
            const target = this.motionTargetFromEvent(event);
            if (!target) return;
            const gsap = window.gsap;
            const scale = target.matches("button, a, .nav-btn, .theme-toggle") ? 0.96 : (target.matches(".test-option-choice") ? 0.975 : 0.985);
            gsap.killTweensOf(target);
            gsap.to(target, { scale, duration: 0.08, ease: "power2.out", transformOrigin: "50% 50%" });
            this.animateTargetIcons(target, "press");
            const release = () => {
                gsap.to(target, { scale: 1, duration: 0.42, ease: "elastic.out(1, 0.42)", clearProps: "scale" });
                document.removeEventListener("pointerup", release, true);
                document.removeEventListener("pointercancel", release, true);
                document.removeEventListener("pointerleave", release, true);
            };
            document.addEventListener("pointerup", release, { once: true, capture: true });
            document.addEventListener("pointercancel", release, true);
            document.addEventListener("pointerleave", release, true);
        },
        handleMotionClick(event) {
            if (!this.motionEnabled()) return;
            const target = this.motionTargetFromEvent(event);
            if (!target) return;
            this.spawnActionBurst(event.clientX, event.clientY, target);
            this.playButtonActionSweep(target);
            this.animateTargetIcons(target, "click");
        },
        handleMotionPointerOver(event) {
            if (!this.motionEnabled()) return;
            const target = this.motionTargetFromEvent(event, "hover");
            if (!target || target.contains(event.relatedTarget)) return;
            target.classList.add("motion-hovered");
            this.animateTargetIcons(target, "hover");
            window.gsap.to(target, {
                y: -3,
                rotateX: 1.2,
                rotateY: -1.4,
                transformPerspective: 700,
                duration: 0.2,
                ease: "power2.out",
            });
        },
        handleMotionPointerOut(event) {
            if (!this.motionEnabled()) return;
            const source = event?.target;
            const target = source?.closest?.(".motion-hovered");
            if (!target || target.contains(event.relatedTarget)) return;
            target.classList.remove("motion-hovered");
            this.resetTargetIcons(target);
            window.gsap.to(target, {
                y: 0,
                rotateX: 0,
                rotateY: 0,
                duration: 0.28,
                ease: "power2.out",
                clearProps: "transform",
            });
        },
        actionIconTargets(target) {
            if (!target || typeof target.querySelectorAll !== "function") return [];
            return Array.from(target.querySelectorAll(".bi, .icon, .option-letter"))
                .filter((icon, index, list) => list.indexOf(icon) === index)
                .filter((icon) => !icon.closest(".admin-main, .admin-modal-backdrop"));
        },
        animateTargetIcons(target, mode = "click") {
            if (!this.motionEnabled()) return;
            const icons = this.actionIconTargets(target);
            if (!icons.length) return;
            const gsap = window.gsap;
            gsap.killTweensOf(icons);
            if (mode === "hover") {
                gsap.to(icons, {
                    y: -1,
                    rotation: target.matches(".test-option-choice") ? 0 : -5,
                    scale: 1.08,
                    duration: 0.18,
                    ease: "power2.out",
                });
                return;
            }
            if (mode === "press") {
                gsap.to(icons, {
                    scale: 0.9,
                    rotation: target.matches(".test-option-choice") ? 0 : 4,
                    duration: 0.08,
                    ease: "power2.out",
                });
                return;
            }
            gsap.timeline()
                .to(icons, {
                    y: -3,
                    scale: 1.24,
                    rotation: target.matches(".test-option-choice") ? 0 : 9,
                    duration: 0.12,
                    ease: "power2.out",
                })
                .to(icons, {
                    y: 0,
                    scale: 1,
                    rotation: 0,
                    duration: 0.36,
                    ease: "elastic.out(1, 0.46)",
                    clearProps: "transform",
                });
        },
        resetTargetIcons(target) {
            if (!this.motionEnabled()) return;
            const icons = this.actionIconTargets(target);
            if (!icons.length) return;
            window.gsap.to(icons, {
                y: 0,
                rotation: 0,
                scale: 1,
                duration: 0.18,
                ease: "power2.out",
                clearProps: "transform",
            });
        },
        playButtonActionSweep(target) {
            if (!target || !target.matches?.(".btn, .icon-btn, .nav-btn, .theme-toggle, .test-question-dot, .test-option-choice")) return;
            target.classList.remove("motion-action-sweep");
            void target.offsetWidth;
            target.classList.add("motion-action-sweep");
            window.setTimeout(() => target.classList.remove("motion-action-sweep"), 620);
        },
        ensureActionBurstLayer() {
            if (typeof document === "undefined") return null;
            let layer = document.querySelector(".action-burst-layer");
            if (!layer) {
                layer = document.createElement("div");
                layer.className = "action-burst-layer";
                document.body.appendChild(layer);
            }
            return layer;
        },
        spawnActionBurst(clientX, clientY, target = null) {
            if (!this.motionEnabled()) return;
            const layer = this.ensureActionBurstLayer();
            if (!layer) return;
            const rect = target?.getBoundingClientRect?.();
            const originX = Number.isFinite(clientX) && clientX > 0 ? clientX : (rect ? rect.left + rect.width / 2 : window.innerWidth / 2);
            const originY = Number.isFinite(clientY) && clientY > 0 ? clientY : (rect ? rect.top + rect.height / 2 : window.innerHeight / 2);
            const gsap = window.gsap;
            const random = gsap.utils.random;
            const colors = ["var(--primary)", "var(--primary-dark)", "var(--ok)", "var(--warn)", "var(--danger)"];
            const count = target?.matches?.(".course-card, .test-card") ? 12 : 8;
            for (let index = 0; index < count; index += 1) {
                const particle = document.createElement("span");
                particle.className = "action-burst-particle";
                particle.style.left = `${originX}px`;
                particle.style.top = `${originY}px`;
                particle.style.setProperty("--burst-color", colors[index % colors.length]);
                layer.appendChild(particle);
                const angle = (Math.PI * 2 * index) / count + random(-0.35, 0.35);
                const distance = random(28, target?.matches?.(".course-card, .test-card") ? 82 : 56);
                gsap.fromTo(particle, {
                    x: 0,
                    y: 0,
                    opacity: 1,
                    scale: random(0.75, 1.25),
                    rotate: random(-45, 45),
                }, {
                    x: Math.cos(angle) * distance,
                    y: Math.sin(angle) * distance,
                    opacity: 0,
                    scale: 0.2,
                    rotate: random(-180, 180),
                    duration: random(0.34, 0.62),
                    ease: "power3.out",
                    onComplete: () => particle.remove(),
                });
            }
        },
        animateNotification(id, type) {
            if (!this.motionEnabled()) return;
            const toast = this.motionDomRoot().querySelector(`.system-toast[data-notice-id="${id}"]`);
            if (!toast) return;
            window.gsap.fromTo(toast, {
                x: 28,
                opacity: 0,
                scale: 0.94,
            }, {
                x: 0,
                opacity: 1,
                scale: 1,
                duration: 0.28,
                ease: "back.out(1.6)",
                clearProps: "transform,opacity",
            });
            if (type === "success") {
                const rect = toast.getBoundingClientRect();
                this.spawnActionBurst(rect.left + 18, rect.top + rect.height / 2, toast);
            }
        },
        queueViewAnimation() {
            if (typeof window === "undefined") return;
            if (this._viewMotionFrame) window.cancelAnimationFrame(this._viewMotionFrame);
            this._viewMotionFrame = window.requestAnimationFrame(() => {
                this._viewMotionFrame = 0;
                this.animateCurrentView();
            });
        },
        animateCurrentView() {
            this.$nextTick(() => {
                this.killGsapDraggables();
                if (!this.motionEnabled()) return;
                const root = this.motionDomRoot();
                const selectorsByView = {
                    dashboard: [
                        ".dashboard-view .left-col > *",
                        ".dashboard-view .center-col > *",
                        ".dashboard-view .right-col > *",
                        ".dashboard-view .quick-stats > div",
                        ".dashboard-view .course-card",
                        ".dashboard-view .test-card",
                        ".dashboard-view .assignment-row",
                        ".dashboard-view .leaderboard-row",
                        ".dashboard-view .activity-item",
                    ],
                    course: [
                        ".course-player-page .course-home-layout > *",
                        ".course-player-page .course-hero",
                        ".course-player-page .course-home-sidebar > *",
                        ".course-player-page .course-outline",
                        ".course-player-page .course-outline-chapter",
                        ".course-player-page .course-outline-block",
                        ".course-player-page .course-block-panel",
                        ".course-player-page .course-block-panel > *",
                    ],
                    test: [
                        ".test-page .test-start-panel",
                        ".test-page .test-result-panel",
                        ".test-page .test-result-summary > *",
                        ".test-page .review-section-row",
                        ".test-page .review-answer-row",
                        ".test-page .test-runner-panel",
                        ".test-page .test-runner-head",
                        ".test-page .test-security-banner",
                        ".test-page .test-question-card",
                        ".test-page .test-question-dot",
                    ],
                    profile: [
                        ".profile-page .profile-hero-panel",
                        ".profile-page .profile-trend-panel",
                        ".profile-page .profile-score-ring",
                        ".profile-page .profile-sidebar-section",
                        ".profile-page .achievement-row",
                        ".profile-page .profile-skill-row",
                        ".profile-page .profile-outcome-row",
                        ".profile-page .profile-trend-stat-grid > div",
                        ".profile-page .profile-week-bar",
                        ".profile-page .profile-trend-timeline-item",
                        ".profile-page .profile-timeline-item",
                        ".profile-page .trend-dot",
                    ],
                    settings: [
                        ".settings-page .settings-page-head",
                        ".settings-page .settings-summary",
                        ".settings-page .settings-band",
                        ".settings-page .settings-band > *",
                        ".settings-page .settings-control-row",
                        ".settings-page .settings-control-card",
                        ".settings-page .settings-mini-section-card",
                    ],
                    publicProfile: [
                        ".public-profile-page .public-profile-topbar",
                        ".public-profile-page .public-profile-cover",
                        ".public-profile-page .public-profile-shell",
                        ".public-profile-page .public-profile-identity",
                        ".public-profile-page .public-profile-section-block",
                        ".public-profile-page .public-score-panel",
                        ".public-profile-page .public-outcome-panel",
                        ".public-profile-page .public-profile-stats > div",
                        ".public-profile-page .public-topic-row",
                        ".public-profile-page .public-week-column",
                        ".public-profile-page .public-recent-row",
                        ".public-profile-page .achievement-row",
                    ],
                    admin: [
                        ".admin-main .admin-sidebar",
                        ".admin-main .admin-catalog",
                        ".admin-main .admin-content > article",
                        ".admin-main .admin-record-detail",
                        ".admin-main .admin-catalog-item",
                        ".admin-main .course-builder-tabs button",
                        ".admin-main .course-builder-tab-panel",
                        ".admin-main .course-learners-summary > div",
                        ".admin-main .course-learner-row",
                        ".admin-main .admin-data-panel",
                    ],
                };
                const selectors = selectorsByView[this.view] || selectorsByView.dashboard;
                const targets = Array.from(root.querySelectorAll(selectors.join(",")))
                    .filter((element, index, list) => list.indexOf(element) === index)
                    .filter((element) => this.view === "admin" || !this.isAdminSurface(element));
                if (!targets.length) {
                    this.refreshGsapDraggables();
                    return;
                }
                const adminMotion = this.view === "admin";
                window.gsap.killTweensOf(targets);
                window.gsap.fromTo(targets, {
                    autoAlpha: 0,
                    y: adminMotion ? 4 : 12,
                }, {
                    autoAlpha: 1,
                    y: 0,
                    duration: adminMotion ? 0.16 : 0.42,
                    stagger: adminMotion ? 0.012 : 0.035,
                    ease: adminMotion ? "power1.out" : "power3.out",
                    clearProps: "opacity,visibility,transform",
                    onComplete: () => {
                        this.refreshGsapDraggables();
                        if (this.view === "profile") this.animateProfileMetrics();
                        if (this.view === "publicProfile") this.animatePublicProfileMetrics();
                        if (this.view === "settings") this.animateSettingsPreview();
                        if (this.view === "course") this.animateCourseMeters();
                        if (this.view === "test") this.animateTestMeters();
                    },
                });
            });
        },
        queueProfileMetricAnimation() {
            if (typeof window === "undefined" || this.view !== "profile") return;
            if (this._profileMotionFrame) window.cancelAnimationFrame(this._profileMotionFrame);
            this._profileMotionFrame = window.requestAnimationFrame(() => {
                this._profileMotionFrame = 0;
                this.animateProfileMetrics();
            });
        },
        animateProfileMetrics() {
            this.$nextTick(() => {
                if (!this.motionEnabled() || this.view !== "profile") return;
                const root = this.motionDomRoot();
                const bars = Array.from(root.querySelectorAll([
                    ".profile-page .profile-overall-track span",
                    ".profile-page .profile-skill-track span",
                    ".profile-page .profile-week-bar-track span",
                    ".profile-page .profile-outcome-stack span",
                    ".profile-page .profile-outcome-row > span",
                ].join(",")));
                if (bars.length) {
                    window.gsap.killTweensOf(bars);
                    window.gsap.fromTo(bars, {
                        scaleX: 0,
                        transformOrigin: "0 50%",
                    }, {
                        scaleX: 1,
                        duration: 0.52,
                        stagger: 0.018,
                        ease: "power3.out",
                        clearProps: "transform",
                    });
                }
                const avatar = root.querySelector(".profile-page .profile-avatar");
                if (avatar) {
                    window.gsap.fromTo(avatar, {
                        scale: 0.88,
                        rotation: -3,
                    }, {
                        scale: 1,
                        rotation: 0,
                        duration: 0.5,
                        ease: "elastic.out(1, 0.45)",
                        clearProps: "transform",
                    });
                }
                const trendLines = Array.from(root.querySelectorAll(".profile-page .trend-line, .profile-page .trend-threshold-line"));
                trendLines.forEach((line) => {
                    let length = 0;
                    try {
                        length = line.getTotalLength();
                    } catch (_err) {
                        length = 0;
                    }
                    if (!length) return;
                    window.gsap.fromTo(line, {
                        strokeDasharray: length,
                        strokeDashoffset: length,
                    }, {
                        strokeDashoffset: 0,
                        duration: 0.62,
                        ease: "power2.out",
                        clearProps: "stroke-dasharray,stroke-dashoffset",
                    });
                });
                const dots = Array.from(root.querySelectorAll(".profile-page .trend-dot"));
                if (dots.length) {
                    window.gsap.fromTo(dots, {
                        scale: 0,
                        opacity: 0,
                    }, {
                        scale: 1,
                        opacity: 1,
                        duration: 0.34,
                        stagger: 0.026,
                        ease: "back.out(2.4)",
                        clearProps: "opacity,transform",
                    });
                }
            });
        },
        animateMeterFills(selector, options = {}) {
            this.$nextTick(() => {
                if (!this.motionEnabled()) return;
                const targets = Array.from(this.motionDomRoot().querySelectorAll(selector))
                    .filter((element, index, list) => list.indexOf(element) === index)
                    .filter((element) => options.includeAdmin || !this.isAdminSurface(element));
                if (!targets.length) return;
                window.gsap.killTweensOf(targets);
                window.gsap.fromTo(targets, {
                    scaleX: 0,
                    transformOrigin: "0 50%",
                }, {
                    scaleX: 1,
                    duration: options.duration ?? 0.52,
                    stagger: options.stagger ?? 0.018,
                    ease: options.ease || "power3.out",
                    clearProps: "transform",
                });
            });
        },
        animatePublicProfileMetrics() {
            if (this.view !== "publicProfile") return;
            this.animateMeterFills(".public-profile-page .public-topic-track span, .public-profile-page .public-week-bar, .public-profile-page .public-outcome-stack span", {
                duration: 0.58,
                stagger: 0.024,
            });
        },
        animateSettingsPreview() {
            if (this.view !== "settings") return;
            this.animateScopedTargets(".settings-page .settings-mini-preview, .settings-page .settings-mini-section-card, .settings-page .settings-mini-score", {
                y: 8,
                duration: 0.34,
                stagger: 0.018,
                includeAdmin: true,
            });
            this.animateMeterFills(".settings-page .settings-mini-bars span, .settings-page .settings-mini-score span", {
                duration: 0.48,
                stagger: 0.026,
                includeAdmin: true,
            });
        },
        animateCourseMeters() {
            if (this.view !== "course") return;
            this.animateMeterFills(".course-player-page .progress-track span, .course-player-page .course-outline-progress span, .course-player-page .course-home-progress span", {
                duration: 0.46,
                stagger: 0.02,
            });
        },
        animateTestMeters() {
            if (this.view !== "test") return;
            this.animateMeterFills(".test-page .test-progress span", {
                duration: 0.34,
                stagger: 0,
            });
        },
        animateScopedTargets(selector, options = {}) {
            this.$nextTick(() => {
                if (!this.motionEnabled()) return;
                const targets = Array.from(this.motionDomRoot().querySelectorAll(selector))
                    .filter((element, index, list) => list.indexOf(element) === index)
                    .filter((element) => options.includeAdmin || !this.isAdminSurface(element));
                if (!targets.length) return;
                window.gsap.killTweensOf(targets);
                window.gsap.fromTo(targets, {
                    autoAlpha: 0,
                    y: options.y ?? 10,
                    scale: options.scale ?? 1,
                }, {
                    autoAlpha: 1,
                    y: 0,
                    scale: 1,
                    duration: options.duration ?? 0.3,
                    stagger: options.stagger ?? 0.02,
                    ease: options.ease || "power3.out",
                    clearProps: "opacity,visibility,transform",
                });
            });
        },
        animateAdminWorkspaceChange() {
            if (this.view !== "admin") return;
            this.animateScopedTargets([
                ".admin-main .admin-content > article",
                ".admin-main .course-builder-tab-panel",
                ".admin-main .admin-record-detail",
                ".admin-main .admin-data-panel",
                ".admin-main .course-learners-summary > div",
                ".admin-main .course-learner-row",
                ".admin-main .admin-catalog-item.active",
            ].join(","), {
                y: 5,
                duration: 0.2,
                stagger: 0.012,
                ease: "power2.out",
                includeAdmin: true,
            });
        },
        animateAdminPreviewFocus() {
            if (this.view !== "admin") return;
            this.animateScopedTargets(".admin-main .course-preview-card, .admin-main .course-preview-panel, .admin-main .course-preview-body, .admin-main .course-preview-editable", {
                y: 4,
                duration: 0.18,
                stagger: 0.01,
                ease: "power2.out",
                includeAdmin: true,
            });
        },
        animateCourseBlockChange() {
            this.animateScopedTargets(".course-player-page .course-block-panel > *", {
                y: 12,
                duration: 0.32,
                stagger: 0.026,
            });
            this.animateCourseMeters();
        },
        animateTestQuestionChange() {
            this.animateScopedTargets(".test-page .test-question-card", {
                y: 8,
                scale: 0.985,
                duration: 0.24,
                ease: "power2.out",
            });
        },
        animateTestStartSequence() {
            this.$nextTick(() => {
                if (!this.motionEnabled()) return;
                const root = this.motionDomRoot();
                const targets = Array.from(root.querySelectorAll([
                    ".test-page .test-runner-head",
                    ".test-page .test-progress",
                    ".test-page .test-security-banner",
                    ".test-page .test-question-nav",
                    ".test-page .test-section-progress",
                    ".test-page .test-question-card",
                    ".test-page .test-runner-actions",
                ].join(","))).filter((element) => !this.isAdminSurface(element));
                if (!targets.length) return;
                const timeline = window.gsap.timeline({ defaults: { ease: "power3.out" } });
                timeline.fromTo(targets, {
                    autoAlpha: 0,
                    y: 14,
                    scale: 0.985,
                }, {
                    autoAlpha: 1,
                    y: 0,
                    scale: 1,
                    duration: 0.44,
                    stagger: 0.045,
                    clearProps: "opacity,visibility,transform",
                });
                timeline.fromTo(root.querySelectorAll(".test-question-dot"), {
                    scale: 0.7,
                }, {
                    scale: 1,
                    duration: 0.32,
                    stagger: 0.018,
                    ease: "back.out(2)",
                    clearProps: "transform",
                }, "-=0.22");
            });
        },
        animateTestOptionSelection(questionId, optionIndex, selected = true) {
            this.$nextTick(() => {
                if (!this.motionEnabled()) return;
                const safeQuestionId = Number(questionId) || 0;
                const safeOptionIndex = Number(optionIndex);
                if (!safeQuestionId || !Number.isFinite(safeOptionIndex)) return;
                const option = this.motionDomRoot().querySelector(`.test-option-choice[data-question-id="${safeQuestionId}"][data-option-index="${safeOptionIndex}"]`);
                if (!option) return;
                const letter = option.querySelector(".option-letter");
                const timeline = window.gsap.timeline();
                timeline.fromTo(option, {
                    scale: selected ? 0.97 : 1.01,
                    x: selected ? -5 : 3,
                }, {
                    scale: 1,
                    x: 0,
                    duration: selected ? 0.3 : 0.2,
                    ease: selected ? "elastic.out(1, 0.48)" : "power2.out",
                    clearProps: "transform",
                });
                if (letter && selected) {
                    timeline.fromTo(letter, {
                        scale: 0.72,
                        rotation: -12,
                    }, {
                        scale: 1,
                        rotation: 0,
                        duration: 0.36,
                        ease: "back.out(2.2)",
                        clearProps: "transform",
                    }, 0);
                }
                if (selected) {
                    const rect = option.getBoundingClientRect();
                    this.spawnActionBurst(rect.left + 18, rect.top + rect.height / 2, option);
                }
            });
        },
        animateTestAnswerProgress(questionId = null) {
            this.$nextTick(() => {
                if (!this.motionEnabled()) return;
                const root = this.motionDomRoot();
                const progress = root.querySelector(".test-page .test-progress span");
                if (progress) {
                    window.gsap.fromTo(progress, {
                        scaleY: 1.85,
                        transformOrigin: "0 50%",
                    }, {
                        scaleY: 1,
                        duration: 0.34,
                        ease: "elastic.out(1, 0.48)",
                        clearProps: "transform",
                    });
                }
                const currentDot = root.querySelector(".test-question-dot.active");
                if (currentDot) {
                    window.gsap.fromTo(currentDot, {
                        scale: 0.82,
                    }, {
                        scale: 1,
                        duration: 0.34,
                        ease: "back.out(2.4)",
                        clearProps: "transform",
                    });
                }
                if (questionId) {
                    const questionIndex = this.testSession.questions.findIndex((question) => Number(question.id) === Number(questionId));
                    const dot = questionIndex >= 0 ? root.querySelectorAll(".test-question-dot")[questionIndex] : null;
                    if (dot) this.playButtonActionSweep(dot);
                }
            });
        },
        killGsapDraggables() {
            const draggables = Array.isArray(this._motionDraggables) ? this._motionDraggables : [];
            draggables.forEach((draggable) => {
                try {
                    draggable.kill();
                } catch (_err) {
                    // Draggable instances can already be detached after Vue rerenders.
                }
            });
            this._motionDraggables = [];
        },
        refreshGsapDraggables() {
            if (!this.motionEnabled() || !window.Draggable || this.view !== "dashboard") return;
            this.killGsapDraggables();
            const cards = Array.from(this.motionDomRoot().querySelectorAll(".dashboard-view .course-card, .dashboard-view .test-card"))
                .filter((card) => !this.isAdminSurface(card));
            this._motionDraggables = cards.map((card) => window.Draggable.create(card, {
                type: "x,y",
                dragResistance: 0.18,
                edgeResistance: 0.82,
                minimumMovement: 8,
                allowNativeTouchScrolling: true,
                dragClickables: false,
                zIndexBoost: false,
                liveSnap: {
                    x: (value) => window.gsap.utils.clamp(-14, 14, value),
                    y: (value) => window.gsap.utils.clamp(-10, 10, value),
                },
                onPress() {
                    card.classList.add("motion-drag-ready");
                },
                onDrag() {
                    window.gsap.set(card, { rotation: this.x * 0.12 });
                },
                onRelease() {
                    card.classList.remove("motion-drag-ready");
                },
                onDragEnd() {
                    window.gsap.to(card, {
                        x: 0,
                        y: 0,
                        rotation: 0,
                        duration: 0.48,
                        ease: "elastic.out(1, 0.38)",
                        clearProps: "transform",
                    });
                },
            })[0]).filter(Boolean);
        },
        sortableFlipTargets(element, selector) {
            if (!element) return [];
            if (!selector) return Array.from(element.children || []);
            return Array.from(element.querySelectorAll(selector));
        },
        captureSortableFlip(element, options = {}) {
            if (!this.motionEnabled() || !window.Flip) return null;
            const targets = this.sortableFlipTargets(element, options.flipTargets || options.draggable);
            if (!targets.length) return null;
            try {
                return window.Flip.getState(targets);
            } catch (_err) {
                return null;
            }
        },
        playSortableFlip(state) {
            if (!state || !this.motionEnabled() || !window.Flip) return;
            try {
                window.Flip.from(state, {
                    duration: 0.18,
                    ease: "power2.out",
                    absolute: false,
                    nested: true,
                    prune: true,
                });
            } catch (_err) {
                // Flip is progressive enhancement; Sortable persistence is the source of truth.
            }
        },
        prefersReducedMotion() {
            return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
        },
        sortableBaseOptions() {
            const reducedMotion = this.prefersReducedMotion();
            return {
                animation: reducedMotion ? 0 : 180,
                easing: "cubic-bezier(0.2, 0, 0, 1)",
                forceFallback: true,
                fallbackOnBody: true,
                fallbackTolerance: 5,
                emptyInsertThreshold: 12,
                ghostClass: "sortable-ghost",
                chosenClass: "sortable-chosen",
                dragClass: "sortable-drag",
            };
        },
        scheduleAdminSortableRefresh() {
            if (typeof window === "undefined") return;
            if (this._adminSortableFrame) {
                window.cancelAnimationFrame(this._adminSortableFrame);
            }
            this._adminSortableFrame = window.requestAnimationFrame(() => {
                this._adminSortableFrame = 0;
                this.$nextTick(() => this.initAdminSortables());
            });
        },
        clearAdminSortables() {
            if (this._adminDragActive) return;
            const sortables = Array.isArray(this._adminSortables) ? this._adminSortables : [];
            sortables.forEach((sortable) => {
                try {
                    sortable.destroy();
                } catch (_err) {
                    // Sortable may already be detached after a Vue render.
                }
            });
            this._adminSortables = [];
        },
        destroyAdminSortables() {
            this._adminDragActive = false;
            if (this._adminSortableFrame) {
                window.cancelAnimationFrame(this._adminSortableFrame);
                this._adminSortableFrame = 0;
            }
            this.clearAdminSortables();
        },
        addAdminSortable(element, options) {
            if (!element || !window.Sortable) return;
            if (!Array.isArray(this._adminSortables)) this._adminSortables = [];
            const onStart = options.onStart;
            const onEnd = options.onEnd;
            let flipState = null;
            this._adminSortables.push(window.Sortable.create(element, {
                ...options,
                onStart: (event) => {
                    this._adminDragActive = true;
                    flipState = this.captureSortableFlip(element, options);
                    if (typeof onStart === "function") onStart(event);
                },
                onEnd: (event) => {
                    let result = null;
                    try {
                        result = typeof onEnd === "function" ? onEnd(event) : null;
                        this.playSortableFlip(flipState);
                        flipState = null;
                    } catch (error) {
                        flipState = null;
                        this._adminDragActive = false;
                        this._adminSortableRefreshPending = false;
                        this.error = error.message || "Unable to reorder item.";
                        this.scheduleAdminSortableRefresh();
                        return;
                    }
                    Promise.resolve(result)
                        .catch((error) => {
                            this.error = error.message || "Unable to reorder item.";
                        })
                        .finally(() => {
                            this._adminDragActive = false;
                            this._adminSortableRefreshPending = false;
                            this.scheduleAdminSortableRefresh();
                        });
                },
            }));
        },
        initAdminSortables() {
            if (this._adminDragActive) {
                this._adminSortableRefreshPending = true;
                return;
            }
            this.clearAdminSortables();
            if (!this.authenticated || !this.isAdmin || this.view !== "admin" || !window.Sortable || !this.$el) return;
            const baseOptions = this.sortableBaseOptions();
            if (this.admin.activeTab === "courses") {
                this.initCourseSortables(baseOptions);
            } else if (this.admin.activeTab === "tests") {
                this.initAdminTestSectionSortable(baseOptions);
            }
        },
        scheduleSettingsSortableRefresh() {
            if (typeof window === "undefined") return;
            if (this._settingsSortableFrame) {
                window.cancelAnimationFrame(this._settingsSortableFrame);
            }
            this._settingsSortableFrame = window.requestAnimationFrame(() => {
                this._settingsSortableFrame = 0;
                this.$nextTick(() => this.initSettingsSortables());
            });
        },
        clearSettingsSortables() {
            if (this._settingsDragActive) return;
            const sortables = Array.isArray(this._settingsSortables) ? this._settingsSortables : [];
            sortables.forEach((sortable) => {
                try {
                    sortable.destroy();
                } catch (_err) {
                    // Sortable may already be detached after Vue rerenders.
                }
            });
            this._settingsSortables = [];
        },
        destroySettingsSortables() {
            this._settingsDragActive = false;
            if (this._settingsSortableFrame) {
                window.cancelAnimationFrame(this._settingsSortableFrame);
                this._settingsSortableFrame = 0;
            }
            this.clearSettingsSortables();
        },
        addSettingsSortable(element, options) {
            if (!element || !window.Sortable) return;
            if (!Array.isArray(this._settingsSortables)) this._settingsSortables = [];
            const onStart = options.onStart;
            const onEnd = options.onEnd;
            let flipState = null;
            this._settingsSortables.push(window.Sortable.create(element, {
                ...options,
                onStart: (event) => {
                    this._settingsDragActive = true;
                    flipState = this.captureSortableFlip(element, options);
                    if (typeof onStart === "function") onStart(event);
                },
                onEnd: (event) => {
                    try {
                        if (typeof onEnd === "function") onEnd(event);
                        this.playSortableFlip(flipState);
                    } catch (error) {
                        this.error = error.message || "Unable to reorder profile section.";
                    } finally {
                        flipState = null;
                        this._settingsDragActive = false;
                        this.scheduleSettingsSortableRefresh();
                    }
                },
            }));
        },
        initSettingsSortables() {
            if (this._settingsDragActive) return;
            this.clearSettingsSortables();
            if (!this.authenticated || this.view !== "settings" || !window.Sortable || !this.$el) return;
            const sectionBoard = this.motionDomRoot().querySelector('[data-sortable-kind="profile-preview-sections"]');
            this.addSettingsSortable(sectionBoard, {
                ...this.sortableBaseOptions(),
                draggable: ".settings-mini-section-card",
                handle: ".settings-mini-drag-handle",
                flipTargets: ".settings-mini-section-card",
                onEnd: (event) => this.handlePublicProfilePreviewSort(event),
            });
        },
        handlePublicProfilePreviewSort(event) {
            const container = event?.to;
            if (!container) return;
            const keys = Array.from(container.querySelectorAll("[data-section-key]"))
                .map((element) => String(element.dataset.sectionKey || "").trim())
                .filter(Boolean);
            if (!keys.length) return;
            const normalized = this.normalizedPublicProfileSectionKeys(keys.join(","));
            this.settings.form.public_profile_section_order = normalized.join(",");
        },
        adminDomRoot() {
            if (this.$el && typeof this.$el.querySelector === "function") return this.$el;
            return document.getElementById("app") || document;
        },
        initCourseSortables(baseOptions) {
            const root = this.adminDomRoot().querySelector(".admin-course-builder");
            if (!root) return;
            const chapterList = root.querySelector('[data-sortable-kind="course-chapters"]');
            this.addAdminSortable(chapterList, {
                ...baseOptions,
                draggable: ".course-chapter-row",
                handle: ".chapter-drag-handle",
                onEnd: (event) => this.handleCourseChapterSort(event),
            });
            root.querySelectorAll('[data-sortable-kind="course-sections"]').forEach((sectionList) => {
                this.addAdminSortable(sectionList, {
                    ...baseOptions,
                    group: "course-sections",
                    draggable: ".course-section-row",
                    handle: ".section-drag-handle",
                    onEnd: (event) => this.handleCourseSectionSort(event),
                });
            });
            root.querySelectorAll('[data-sortable-kind="course-blocks"]').forEach((blockList) => {
                this.addAdminSortable(blockList, {
                    ...baseOptions,
                    group: "course-blocks",
                    draggable: ".course-content-item",
                    handle: ".course-block-drag-handle",
                    onEnd: (event) => this.handleCourseBlockSort(event),
                });
            });
        },
        initAdminTestSectionSortable(baseOptions) {
            const sectionList = this.adminDomRoot().querySelector('[data-sortable-kind="test-sections"]');
            this.addAdminSortable(sectionList, {
                ...baseOptions,
                draggable: ".admin-section-card",
                handle: ".admin-section-drag-handle",
                onEnd: (event) => this.handleAdminTestSectionSort(event),
            });
        },
        directChildIds(parent, selector, dataKey) {
            if (!parent) return [];
            return Array.from(parent.children || [])
                .filter((child) => child.matches(selector))
                .map((child) => Number(child.dataset?.[dataKey] || 0))
                .filter((id) => Number.isFinite(id) && id > 0);
        },
        courseChapterMap(course = this.activeAdminCourse) {
            return new Map((course?.chapters || []).map((chapter) => [Number(chapter.id), chapter]));
        },
        courseSectionMap(course = this.activeAdminCourse) {
            const sections = new Map();
            for (const chapter of course?.chapters || []) {
                for (const section of chapter.sections || []) {
                    sections.set(Number(section.id), section);
                }
            }
            return sections;
        },
        courseBlockMap(course = this.activeAdminCourse) {
            const blocks = new Map();
            for (const chapter of course?.chapters || []) {
                for (const section of chapter.sections || []) {
                    for (const block of section.blocks || []) {
                        blocks.set(Number(block.id), block);
                    }
                }
            }
            return blocks;
        },
        handleCourseChapterSort(event) {
            const course = this.activeAdminCourse;
            const ids = this.directChildIds(event?.to, ".course-chapter-row", "chapterId");
            if (!course?.id || !ids.length) return;
            const byId = this.courseChapterMap(course);
            const ordered = ids.map((id) => byId.get(id)).filter(Boolean);
            ordered.forEach((chapter, index) => {
                chapter.position = index + 1;
            });
            course.chapters = ordered;
            return this.persistCourseChapterOrder(ordered);
        },
        async persistCourseChapterOrder(chapters) {
            if (!chapters.length) return;
            this.admin.courseSortSaving = true;
            try {
                await Promise.all(chapters.map((chapter, index) => this.request("PATCH", `/webapi/admin/course-chapters/${chapter.id}`, {
                    title: String(chapter.title || "").trim(),
                    description: String(chapter.description || ""),
                    estimated_minutes: Number(chapter.estimated_minutes) || 0,
                    learning_objectives: Array.isArray(chapter.learning_objectives) ? chapter.learning_objectives : [],
                    position: index + 1,
                })));
            } catch (error) {
                const message = error.message;
                try {
                    await this.loadAdmin();
                } finally {
                    this.error = message;
                }
            } finally {
                this.admin.courseSortSaving = false;
                this.scheduleAdminSortableRefresh();
            }
        },
        handleCourseSectionSort() {
            const course = this.activeAdminCourse;
            const root = this.adminDomRoot().querySelector(".admin-course-builder");
            if (!course?.id || !root) return;
            const chapterById = this.courseChapterMap(course);
            const sectionById = this.courseSectionMap(course);
            const updates = [];
            root.querySelectorAll('[data-sortable-kind="course-sections"]').forEach((sectionList) => {
                const chapterId = Number(sectionList.dataset?.chapterId || 0);
                const chapter = chapterById.get(chapterId);
                if (!chapter) return;
                const orderedSections = [];
                this.directChildIds(sectionList, ".course-section-row", "sectionId").forEach((sectionId, index) => {
                    const section = sectionById.get(sectionId);
                    if (!section) return;
                    section.chapter_id = chapterId;
                    section.position = index + 1;
                    orderedSections.push(section);
                    updates.push({ section, chapterId, position: index + 1 });
                });
                chapter.sections = orderedSections;
            });
            return this.persistCourseSectionOrder(updates);
        },
        async persistCourseSectionOrder(updates) {
            if (!updates.length) return;
            this.admin.courseSortSaving = true;
            try {
                await Promise.all(updates.map(({ section, chapterId, position }) => this.request("PATCH", `/webapi/admin/course-sections/${section.id}`, {
                    chapter_id: chapterId,
                    title: String(section.title || "").trim(),
                    description: String(section.description || ""),
                    estimated_minutes: Number(section.estimated_minutes) || 0,
                    position,
                })));
            } catch (error) {
                const message = error.message;
                try {
                    await this.loadAdmin();
                } finally {
                    this.error = message;
                }
            } finally {
                this.admin.courseSortSaving = false;
                this.scheduleAdminSortableRefresh();
            }
        },
        handleCourseBlockSort() {
            const course = this.activeAdminCourse;
            const root = this.adminDomRoot().querySelector(".admin-course-builder");
            if (!course?.id || !root) return;
            const sectionById = this.courseSectionMap(course);
            const blockById = this.courseBlockMap(course);
            const updates = [];
            root.querySelectorAll('[data-sortable-kind="course-blocks"]').forEach((blockList) => {
                const sectionId = Number(blockList.dataset?.sectionId || 0);
                const section = sectionById.get(sectionId);
                if (!section) return;
                const orderedBlocks = [];
                this.directChildIds(blockList, ".course-content-item", "blockId").forEach((blockId, index) => {
                    const block = blockById.get(blockId);
                    if (!block) return;
                    block.section_id = sectionId;
                    block.position = index + 1;
                    orderedBlocks.push(block);
                    updates.push({ block, sectionId, position: index + 1 });
                });
                section.blocks = orderedBlocks;
            });
            return this.persistCourseBlockOrder(updates);
        },
        courseBlockPayloadFromBlock(block, sectionId, position) {
            const blockType = String(block?.block_type || "rich_text");
            return {
                section_id: Number(sectionId) || Number(block?.section_id) || this.activeAdminCourseFirstSectionId,
                title: String(block?.title || "").trim(),
                description: String(block?.description || ""),
                block_type: blockType,
                position,
                required: Boolean(block?.required),
                content: block?.content && typeof block.content === "object" ? { ...block.content } : {},
                estimated_minutes: Number(block?.estimated_minutes) || 0,
                alt_text: String(block?.alt_text || ""),
                transcript: String(block?.transcript || ""),
                source_label: String(block?.source_label || ""),
                rubric: block?.rubric && typeof block.rubric === "object" ? { ...block.rubric } : {},
                completion_rule: String(block?.completion_rule || "manual"),
                asset_id: Number(block?.asset?.id) || null,
                external_url: String(block?.external_url || "").trim() || null,
                test_config_id: Number(block?.test_config?.id) || null,
                gate_type: blockType === "assessment" ? String(block?.gate_type || "inline") : "none",
                completion_threshold_percent: Number(block?.completion_threshold_percent) || 95,
                strict_media: Boolean(block?.strict_media),
                max_media_violations: Number(block?.max_media_violations) || 0,
                xp_reward: Number(block?.xp_reward) || 0,
            };
        },
        async persistCourseBlockOrder(updates) {
            if (!updates.length) return;
            this.admin.courseSortSaving = true;
            try {
                await Promise.all(updates.map(({ block, sectionId, position }) => this.request(
                    "PATCH",
                    `/webapi/admin/course-blocks/${block.id}`,
                    this.courseBlockPayloadFromBlock(block, sectionId, position)
                )));
            } catch (error) {
                const message = error.message;
                try {
                    await this.loadAdmin();
                } finally {
                    this.error = message;
                }
            } finally {
                this.admin.courseSortSaving = false;
                this.scheduleAdminSortableRefresh();
            }
        },
        handleAdminTestSectionSort(event) {
            const ids = this.directChildIds(event?.to, ".admin-section-card", "sectionId");
            if (!ids.length) return;
            const byId = new Map((this.activeAdminTestSections || []).map((section) => [Number(section.id), section]));
            const updates = [];
            ids.forEach((sectionId, index) => {
                const section = byId.get(sectionId);
                if (!section) return;
                section.position = index + 1;
                updates.push({ section, position: index + 1 });
            });
            return this.persistAdminTestSectionOrder(updates);
        },
        async persistAdminTestSectionOrder(updates) {
            if (!updates.length) return;
            try {
                await Promise.all(updates.map(({ section, position }) => this.request("PATCH", `/webapi/admin/test-sections/${section.id}`, {
                    title: String(section.title || "").trim(),
                    questions_per_attempt: Number(section.questions_per_attempt) || 0,
                    shuffle_questions: Boolean(section.shuffle_questions),
                    position,
                })));
            } catch (error) {
                const message = error.message;
                try {
                    await this.loadAdmin();
                } finally {
                    this.error = message;
                }
            } finally {
                this.scheduleAdminSortableRefresh();
            }
        },
        toggleAdminCatalog() {
            this.admin.catalogCollapsed = !this.admin.catalogCollapsed;
        },
        routePositiveInt(value) {
            const number = Number(value);
            return Number.isInteger(number) && number > 0 ? number : 0;
        },
        currentRouteParams() {
            try {
                return new URLSearchParams(window.location.search || "");
            } catch (_err) {
                return new URLSearchParams();
            }
        },
        applyAdminRouteState(params = this.currentRouteParams()) {
            const tabs = new Set(["tests", "courses", "users", "analytics", "assignments"]);
            const courseTabs = new Set(["overview", "content", "preview", "access", "learners", "insights"]);
            const tab = String(params.get("tab") || "").trim();
            if (tabs.has(tab)) this.admin.activeTab = tab;
            const courseTab = String(params.get("courseTab") || params.get("course_tab") || "").trim();
            if (courseTabs.has(courseTab)) this.admin.courseBuilderTab = courseTab;
            const courseId = this.routePositiveInt(params.get("course"));
            if (courseId) this.admin.selectedCourseId = courseId;
            const testId = this.routePositiveInt(params.get("test"));
            if (testId) this.admin.selectedTestConfigId = testId;
            const userId = this.routePositiveInt(params.get("user"));
            if (userId) this.admin.selectedUserId = userId;
            const attemptId = this.routePositiveInt(params.get("attempt"));
            if (attemptId) this.admin.selectedUserAttemptId = attemptId;
            const previewBlockId = this.routePositiveInt(params.get("previewBlock") || params.get("preview_block"));
            if (previewBlockId) this.admin.coursePreviewBlockId = previewBlockId;
            this.admin.catalogCollapsed = params.get("catalog") === "collapsed";
        },
        applyCourseRouteState(params = this.currentRouteParams()) {
            const mode = String(params.get("mode") || "").trim();
            this.courseSession.mode = mode === "player" ? "player" : "home";
            const blockId = this.routePositiveInt(params.get("block"));
            this.courseSession.active_block_id = blockId || 0;
        },
        adminRoutePath() {
            const params = new URLSearchParams();
            const tab = ["tests", "courses", "users", "analytics", "assignments"].includes(this.admin.activeTab)
                ? this.admin.activeTab
                : "tests";
            params.set("tab", tab);
            if (this.admin.catalogCollapsed) params.set("catalog", "collapsed");
            if (tab === "courses") {
                if (this.admin.selectedCourseId) params.set("course", String(this.admin.selectedCourseId));
                if (this.admin.courseBuilderTab) params.set("courseTab", String(this.admin.courseBuilderTab));
                if (this.admin.coursePreviewBlockId) params.set("previewBlock", String(this.admin.coursePreviewBlockId));
            } else if (tab === "users") {
                if (this.admin.selectedUserId) params.set("user", String(this.admin.selectedUserId));
                if (this.admin.selectedUserAttemptId) params.set("attempt", String(this.admin.selectedUserAttemptId));
            } else if (this.admin.selectedTestConfigId) {
                params.set("test", String(this.admin.selectedTestConfigId));
            }
            return `/admin?${params.toString()}`;
        },
        courseRoutePath() {
            const courseId = Number(this.courseSession.course_id) || 0;
            if (!courseId) return "/dashboard";
            const params = new URLSearchParams();
            params.set("mode", this.courseSession.mode === "player" ? "player" : "home");
            if (this.courseSession.active_block_id) params.set("block", String(this.courseSession.active_block_id));
            return `/courses/${courseId}?${params.toString()}`;
        },
        syncRouteState() {
            if (this.booting || !this.authenticated) return;
            const target = this.viewToPath(this.view);
            const current = `${window.location.pathname}${window.location.search}`;
            if (target && target !== current) {
                window.history.replaceState({}, "", target);
            }
        },
        pathToView(pathname) {
            const path = String(pathname || "/").replace(/\/+$/, "") || "/";
            if (path === "/profile/settings") return "settings";
            if (path === "/profile") return "profile";
            if (path.startsWith("/profile/")) {
                const rawUsername = path.slice("/profile/".length);
                try {
                    this.publicProfile.username = decodeURIComponent(rawUsername);
                } catch (_err) {
                    this.publicProfile.username = rawUsername;
                }
                return "publicProfile";
            }
            if (path.startsWith("/courses/")) {
                const rawId = Number(path.slice("/courses/".length).split("/")[0]);
                this.courseSession.course_id = Number.isFinite(rawId) ? rawId : 0;
                this.applyCourseRouteState();
                return "course";
            }
            if (path === "/test") return "test";
            if (path === "/admin") {
                this.applyAdminRouteState();
                return "admin";
            }
            return "dashboard";
        },
        viewToPath(view) {
            if (view === "settings") return "/profile/settings";
            if (view === "publicProfile") {
                const username = String(this.publicProfile.username || this.me?.username || "").trim();
                return username ? `/profile/${encodeURIComponent(username)}` : "/dashboard";
            }
            if (view === "profile") return "/profile";
            if (view === "course") return this.courseRoutePath();
            if (view === "test") return "/test";
            if (view === "admin") return this.adminRoutePath();
            return "/dashboard";
        },
        clearNotices() {
            this.error = "";
            this.success = "";
        },
        emptyDashboardState() {
            return {
                profile: {
                    user: { credits: 0 },
                    tests_done: 0,
                    success_rate_percent: 0,
                },
                social_dashboard: {
                    tests: [],
                    courses: [],
                    assignments: [],
                    learning_assignments: [],
                    active_users: [],
                    recent_results: [],
                    following_user_ids: [],
                    leaderboard: [],
                },
                comments_by_test: {},
            };
        },
        normalizeCourse(course) {
            const normalized = {
                ...(course || {}),
                chapters: Array.isArray(course?.chapters) ? course.chapters : [],
                progress: course?.progress || null,
                skills: Array.isArray(course?.skills) ? course.skills : [],
                learning_objectives: Array.isArray(course?.learning_objectives) ? course.learning_objectives : [],
            };
            normalized.chapters = normalized.chapters.map((chapter) => ({
                ...(chapter || {}),
                learning_objectives: Array.isArray(chapter?.learning_objectives) ? chapter.learning_objectives : [],
                sections: Array.isArray(chapter?.sections)
                    ? chapter.sections.map((section) => ({
                        ...(section || {}),
                        blocks: Array.isArray(section?.blocks) ? section.blocks.map((block) => ({
                            ...(block || {}),
                            rubric: block?.rubric && typeof block.rubric === "object" ? block.rubric : {},
                        })) : [],
                    }))
                    : [],
            }));
            return normalized;
        },
        normalizeDashboard(data) {
            const fallback = this.emptyDashboardState();
            const profile = data?.profile || {};
            const social = {
                ...fallback.social_dashboard,
                ...(data?.social_dashboard || {}),
            };
            const arrayKeys = [
                "tests",
                "courses",
                "assignments",
                "learning_assignments",
                "active_users",
                "recent_results",
                "following_user_ids",
                "leaderboard",
            ];
            for (const key of arrayKeys) {
                social[key] = Array.isArray(social[key]) ? social[key] : [];
            }
            social.courses = social.courses.map((course) => this.normalizeCourse(course));
            return {
                ...fallback,
                ...(data || {}),
                profile: {
                    ...fallback.profile,
                    ...profile,
                    user: {
                        ...fallback.profile.user,
                        ...(profile.user || {}),
                    },
                },
                social_dashboard: social,
                comments_by_test: data?.comments_by_test && typeof data.comments_by_test === "object"
                    ? data.comments_by_test
                    : {},
            };
        },
        initTheme() {
            let stored = null;
            try {
                stored = window.localStorage.getItem("assessment-platform-theme");
            } catch (_err) {
                stored = null;
            }
            const systemDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
            this.theme = stored === "dark" || stored === "light" ? stored : (systemDark ? "dark" : "light");
            this.applyTheme();
        },
        applyTheme() {
            document.documentElement.dataset.theme = this.theme;
        },
        toggleTheme() {
            this.theme = this.theme === "dark" ? "light" : "dark";
            try {
                window.localStorage.setItem("assessment-platform-theme", this.theme);
            } catch (_err) {
                // The visual theme still applies for this session if persistence is unavailable.
            }
            this.applyTheme();
        },
        formatDate(value) {
            if (!value) return "-";
            try {
                return new Date(value).toLocaleString();
            } catch (_err) {
                return String(value);
            }
        },
        formatDateOnly(value) {
            if (!value) return "-";
            try {
                return new Date(value).toLocaleDateString();
            } catch (_err) {
                return String(value).split(",")[0] || String(value);
            }
        },
        formatPercent(value, digits = 2) {
            const number = Number(value);
            if (!Number.isFinite(number)) return "-";
            return `${number.toFixed(digits)}%`;
        },
        formatDurationMinutes(value) {
            const minutes = Math.max(Number(value) || 0, 0);
            if (!minutes) return "No estimate";
            if (minutes < 60) return `${minutes} min`;
            const hours = Math.floor(minutes / 60);
            const remainder = minutes % 60;
            return remainder ? `${hours}h ${remainder}m` : `${hours}h`;
        },
        parseTextLines(value) {
            const seen = new Set();
            return String(value || "")
                .split(/\r?\n|,/)
                .map((item) => item.trim())
                .filter((item) => {
                    if (!item) return false;
                    const key = item.toLowerCase();
                    if (seen.has(key)) return false;
                    seen.add(key);
                    return true;
                });
        },
        linesFromList(value) {
            return (Array.isArray(value) ? value : []).filter(Boolean).join("\n");
        },
        rubricFromText(value) {
            const criteria = this.parseTextLines(value).map((label, index) => ({
                id: index + 1,
                label,
                points: 1,
            }));
            return criteria.length ? { criteria } : {};
        },
        rubricToText(value) {
            const criteria = Array.isArray(value?.criteria) ? value.criteria : [];
            return criteria.map((item) => item.label || item.title || "").filter(Boolean).join("\n");
        },
        profileTooltipEvents(content) {
            const text = String(content || "").trim();
            return {
                mouseenter: (event) => this.showProfileTooltip(event, text),
                mousemove: (event) => this.moveProfileTooltip(event),
                mouseleave: () => this.hideProfileTooltip(),
                focus: (event) => this.showProfileTooltip(event, text),
                blur: () => this.hideProfileTooltip(),
            };
        },
        showProfileTooltip(event, text) {
            if (!text) return;
            this.profileTooltip.text = text;
            this.profileTooltip.visible = true;
            this.positionProfileTooltip(event);
        },
        moveProfileTooltip(event) {
            if (!this.profileTooltip.visible) return;
            this.positionProfileTooltip(event);
        },
        hideProfileTooltip() {
            this.profileTooltip.visible = false;
        },
        positionProfileTooltip(event) {
            const offset = 14;
            const width = 320;
            const lineCount = String(this.profileTooltip.text || "").split("\n").length;
            const height = Math.min(260, 28 + lineCount * 19);
            const viewportWidth = window.innerWidth || document.documentElement.clientWidth || 1200;
            const viewportHeight = window.innerHeight || document.documentElement.clientHeight || 800;
            let sourceX = Number(event?.clientX);
            let sourceY = Number(event?.clientY);
            if (!Number.isFinite(sourceX) || !Number.isFinite(sourceY)) {
                const rect = event?.currentTarget?.getBoundingClientRect?.();
                sourceX = rect ? rect.left + Math.min(rect.width, 160) : 24;
                sourceY = rect ? rect.top + Math.min(rect.height, 24) : 24;
            }
            let x = sourceX + offset;
            let y = sourceY + offset;
            if (x + width > viewportWidth - 12) x = sourceX - width - offset;
            if (y + height > viewportHeight - 12) y = sourceY - height - offset;
            this.profileTooltip.x = Math.max(12, Math.round(x));
            this.profileTooltip.y = Math.max(12, Math.round(y));
        },
        profileOverallHoverTitle() {
            const breakdown = this.profileOutcomeBreakdown;
            const passed = breakdown.find((item) => item.key === "pass")?.count || 0;
            const failed = breakdown.find((item) => item.key === "fail")?.count || 0;
            const disqualified = breakdown.find((item) => item.key === "dq")?.count || 0;
            return [
                `Completed attempts: ${this.profileStats.testsDone}`,
                `Passed: ${passed}`,
                `Failed: ${failed}`,
                `Disqualified: ${disqualified}`,
                `Overall pass rate: ${this.formatPercent(this.profileStats.successRate, 2)}`,
            ].join("\n");
        },
        profileOutcomeHoverTitle(item) {
            const total = Math.max(this.profileOutcomeBreakdown.reduce((sum, entry) => sum + entry.count, 0), 1);
            return [
                `${item.label}`,
                `${item.count} of ${total} completed attempts`,
                `${item.percent}% of all outcomes`,
                item.key === "dq" ? "Disqualified attempts are separated from standard failed attempts." : "Outcome mix is calculated from all completed attempts.",
            ].join("\n");
        },
        profileSkillHoverTitle(skill) {
            return [
                `${skill.topic}`,
                `Attempts: ${skill.attempts}`,
                `Pass rate: ${skill.passRate}%`,
                `Average score: ${skill.avgScore}%`,
                `Latest score: ${skill.latestScore}%`,
                `Best score: ${skill.best}%`,
                `Passed / failed / disqualified: ${skill.passed} / ${skill.failed} / ${skill.disqualified}`,
                `Last attempt: ${this.formatDate(skill.lastAt)}`,
            ].join("\n");
        },
        profileTrendMetricTitle(metric) {
            const stats = this.profileTrendStats;
            if (!stats.attempts) return `No attempts in ${this.profileTrendRangeLabel}.`;
            const details = {
                latest: [
                    `Latest selected attempt: ${stats.latestScore}`,
                    `First selected attempt: ${stats.firstScore}`,
                    `Net change: ${stats.changeLabel}`,
                ],
                average: [
                    `Mean score across ${stats.attempts} selected attempts: ${stats.averageScore}`,
                    `Median score: ${stats.medianScore}`,
                    `Deviation: ${stats.deviationLabel}`,
                ],
                median: [
                    `Middle score across ${stats.attempts} selected attempts: ${stats.medianScore}`,
                    `Average score: ${stats.averageScore}`,
                    `Range: ${stats.rangeLabel}`,
                ],
                best: [
                    `Highest selected score: ${stats.bestScore}`,
                    `Lowest selected score: ${stats.lowScore}`,
                    `Spread: ${stats.spread}%`,
                ],
                deviation: [
                    `Score stability across ${stats.attempts} selected attempts: ${stats.deviationLabel}`,
                    "Lower deviation means attempts are more consistent.",
                    `Range: ${stats.rangeLabel}`,
                ],
                range: [
                    `Lowest to highest selected score: ${stats.rangeLabel}`,
                    `Spread: ${stats.spread}%`,
                    `Attempts included: ${stats.attempts}`,
                ],
            };
            return [`${this.profileTrendRangeLabel}`, ...(details[metric] || [])].join("\n");
        },
        profileTrendChartHoverTitle() {
            const stats = this.profileTrendStats;
            if (!stats.attempts) return `No score history in ${this.profileTrendRangeLabel}.`;
            return [
                `${this.profileTrendRangeLabel}`,
                `Attempts: ${stats.attempts}`,
                `First / latest: ${stats.firstScore} -> ${stats.latestScore}`,
                `Net change: ${stats.changeLabel}`,
                `Average / median: ${stats.averageScore} / ${stats.medianScore}`,
                `Best / low: ${stats.bestScore} / ${stats.lowScore}`,
                stats.passingThresholdLabel !== "-" ? `Passing threshold: ${stats.passingThresholdLabel}` : "",
                `Deviation: ${stats.deviationLabel}`,
            ].filter(Boolean).join("\n");
        },
        profileTrendPointTitle(point) {
            return [
                `${point.topic} | ${point.level}`,
                `Score: ${point.score}%`,
                point.threshold !== null ? `Passing threshold: ${point.threshold}%` : "",
                `Status: ${point.status}`,
                `Completed: ${this.formatDate(point.date)}`,
            ].filter(Boolean).join("\n");
        },
        profileResultHoverTitle(item) {
            const percent = Number.isFinite(Number(item?.success_percent)) ? this.formatPercent(item.success_percent, 2) : "-";
            const threshold = Number(item?.passing_percent);
            return [
                `${item.topic_name || "General"} | ${item.level_name || "Assessment"}`,
                `Attempt ID: ${item.attempt_id || "-"}`,
                `Status: ${this.resultStatusText(item)}`,
                `Score: ${this.scoreLabel(item)} (${percent})`,
                Number.isFinite(threshold) && threshold > 0 ? `Passing threshold: ${this.formatPercent(threshold, 0)}` : "",
                `Completed: ${this.formatDate(item.ended_at)}`,
            ].filter(Boolean).join("\n");
        },
        profileWeekDayTitle(day) {
            const weekAttempts = Math.max(Number(this.profileWeekSummary.attempts) || 0, 1);
            const share = Math.round((Number(day.attempts) || 0) / weekAttempts * 100);
            return [
                `${day.label}${day.isToday ? " (today)" : ""}`,
                `Attempts: ${day.attempts} (${share}% of this week)`,
                `Average score: ${day.avgScore}%`,
                `Passed / failed / disqualified / abandoned: ${day.passed} / ${day.failed} / ${day.disqualified} / ${day.abandoned}`,
            ].join("\n");
        },
        userRankFor(user) {
            const source = user || {};
            const id = Number(source.id ?? source.user_id);
            if (Number.isFinite(id) && id > 0 && this.topUserRankMap.byId[id]) {
                return this.topUserRankMap.byId[id];
            }
            const username = String(source.username || source || "").trim().toLowerCase();
            return username ? this.topUserRankMap.byUsername[username] || null : null;
        },
        userRankTitle(user) {
            const rank = this.userRankFor(user);
            return rank ? `${rank.label} weekly performance status` : "";
        },
        userDisplayRankFor(user) {
            return this.isOfficialUser(user) ? null : this.userRankFor(user);
        },
        isOfficialUser(user) {
            const source = user || {};
            let role = String(source.role || "").toLowerCase();
            const sourceId = Number(source.id ?? source.user_id);
            const meId = Number(this.me?.id);
            const username = String(source.username || source || "").trim().toLowerCase();
            const meUsername = String(this.me?.username || "").trim().toLowerCase();
            if (!role && ((Number.isFinite(sourceId) && sourceId === meId) || (username && username === meUsername))) {
                role = String(this.me?.role || "").toLowerCase();
            }
            return role === "admin" || role === "super_admin";
        },
        can(permission, scopeType = "site", scopeId = null) {
            const targetPermission = String(permission || "").trim();
            if (!targetPermission || !this.me) return false;
            if (this.me.role === "super_admin") return true;
            if (targetPermission === "course.create") return this.me.can_create_courses !== false;
            if (targetPermission === "assessment.create") return this.me.can_create_assessments !== false;
            const cleanScope = String(scopeType || "site");
            const cleanScopeId = cleanScope === "site" ? null : Number(scopeId) || 0;
            const grants = Array.isArray(this.me.access_grants) ? this.me.access_grants : [];
            return grants.some((grant) => {
                if (grant.permission !== targetPermission) return false;
                if (grant.scope_type === "site") return true;
                return grant.scope_type === cleanScope && Number(grant.scope_id) === cleanScopeId;
            });
        },
        canPublishCourse(course = this.activeAdminCourse) {
            return this.can("course.publish", "course", course?.id);
        },
        canPublishAssessment(config = this.activeAdminTestConfig) {
            return this.can("assessment.publish", "assessment", config?.id);
        },
        canMarkOfficialContent() {
            return this.can("content.mark_official");
        },
        canManageAccessTarget(mode, target) {
            if (!target?.id) return false;
            if (Number(target.created_by_id) === Number(this.me?.id)) return true;
            const scope = mode === "course" ? "course" : "assessment";
            return this.can("access.manage", scope, target.id);
        },
        contentStatusLabel(item) {
            const status = String(item?.approval_status || item?.status || "").replace(/_/g, " ").trim();
            return status ? status.replace(/\b\w/g, (char) => char.toUpperCase()) : "Draft";
        },
        contentSourceBadges(item) {
            const badges = [];
            const official = Boolean(item?.official || item?.content_origin === "official");
            badges.push({ label: official ? "Official" : "User-created", kind: official ? "official" : "user" });
            const creator = String(item?.created_by_username || "").trim();
            badges.push({ label: creator ? `Created by ${creator}` : "Created by Platform", kind: "creator" });
            badges.push({ label: this.contentStatusLabel(item), kind: "state" });
            return badges;
        },
        displayPermission(permission) {
            return String(permission || "")
                .replace(/\./g, " ")
                .replace(/_/g, " ")
                .replace(/\b\w/g, (char) => char.toUpperCase());
        },
        userInitials(username) {
            const text = String(username || "").trim();
            if (!text) return "?";
            const parts = text.split(/\s+/).filter(Boolean);
            if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
            return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
        },
        avatarStyle(username, imageUrl = "") {
            const cleanImageUrl = String(imageUrl || "").trim().replace(/["\\]/g, "");
            if (cleanImageUrl) {
                return {
                    backgroundImage: `url("${cleanImageUrl}")`,
                    backgroundSize: "cover",
                    backgroundPosition: "center",
                };
            }
            const text = String(username || "");
            let hash = 0;
            for (let i = 0; i < text.length; i += 1) {
                hash = (hash << 5) - hash + text.charCodeAt(i);
                hash |= 0;
            }
            const hue = Math.abs(hash) % 360;
            return {
                backgroundColor: `hsl(${hue} 30% 42%)`,
            };
        },
        toggleProfileMenu() {
            this.profileMenuOpen = !this.profileMenuOpen;
        },
        closeProfileMenu() {
            this.profileMenuOpen = false;
        },
        async goToProfile() {
            this.closeProfileMenu();
            await this.setView("profile");
        },
        async goToSettings() {
            this.closeProfileMenu();
            await this.setView("settings");
        },
        async goToOwnPublicProfile() {
            const username = String(this.me?.username || "").trim();
            if (!username) return;
            this.publicProfile.username = username;
            await this.setView("publicProfile");
        },
        resetAdminTestFilters() {
            this.admin.testFilters = {
                status: "",
                topic: "",
                duration_min: "",
                duration_max: "",
                passing_min: "",
                passing_max: "",
            };
        },
        normalizedIdList(value) {
            if (Array.isArray(value)) {
                return Array.from(
                    new Set(value.map((item) => Number(item)).filter((item) => Number.isInteger(item) && item > 0)),
                ).sort((a, b) => a - b);
            }
            return this.parseIdList(value);
        },
        usersByIds(ids) {
            const selected = new Set(this.normalizedIdList(ids));
            return (this.admin.users || []).filter((user) => selected.has(Number(user.id)));
        },
        groupsByIds(ids) {
            const selected = new Set(this.normalizedIdList(ids));
            return (this.admin.groups || []).filter((group) => selected.has(Number(group.id)));
        },
        isIdSelected(list, id) {
            return this.normalizedIdList(list).includes(Number(id));
        },
        toggleIdSelection(target, field, id, checked) {
            const selected = new Set(this.normalizedIdList(target?.[field] || []));
            const numericId = Number(id);
            if (!Number.isInteger(numericId) || numericId <= 0) return;
            if (checked) selected.add(numericId);
            else selected.delete(numericId);
            target[field] = Array.from(selected).sort((a, b) => a - b);
        },
        removeIdSelection(target, field, id) {
            this.toggleIdSelection(target, field, id, false);
        },
        roleLabel(role) {
            return String(role || "user")
                .replace(/_/g, " ")
                .replace(/\b\w/g, (letter) => letter.toUpperCase());
        },
        commentVisibleCount(testId) {
            return this.commentVisibleCounts[testId] || 2;
        },
        visibleComments(testId) {
            const comments = this.dashboard.comments_by_test[testId] || [];
            const visibleCount = this.commentVisibleCount(testId);
            return comments.slice(0, visibleCount);
        },
        hasMoreComments(testId) {
            const comments = this.dashboard.comments_by_test[testId] || [];
            return comments.length > this.commentVisibleCount(testId);
        },
        showMoreComments(testId) {
            const comments = this.dashboard.comments_by_test[testId] || [];
            const current = this.commentVisibleCount(testId);
            this.commentVisibleCounts[testId] = Math.min(comments.length, current + 2);
        },
        commentCount(testId) {
            return (this.dashboard.comments_by_test[testId] || []).length;
        },
        lastCommentLabel(testId) {
            const comments = this.dashboard.comments_by_test[testId] || [];
            if (!comments.length) return "";
            return `Last note ${this.formatDate(comments[0].created_at)}`;
        },
        async openResults(test) {
            this.clearNotices();
            this.resultsModal = {
                open: true,
                loading: true,
                test,
                attempts: [],
            };
            this.busy = true;
            try {
                const attempts = await this.request("GET", `/webapi/tests/${test.id}/results`);
                this.resultsModal.attempts = attempts || [];
            } catch (error) {
                this.error = error.message;
                this.resultsModal.open = false;
            } finally {
                this.resultsModal.loading = false;
                this.busy = false;
            }
        },
        closeResults() {
            this.resultsModal = {
                open: false,
                loading: false,
                test: null,
                attempts: [],
            };
        },
        clearTestTimer() {
            if (this.testSession.timer_id) {
                window.clearInterval(this.testSession.timer_id);
                this.testSession.timer_id = null;
            }
        },
        resetTestSession() {
            this.clearTestTimer();
            this.testSession = {
                active: false,
                loading: false,
                submitting: false,
                submit_confirm_open: false,
                test: null,
                attempt_id: 0,
                duration_seconds: 0,
                remaining_seconds: 0,
                passing_percent: 0,
                remaining_credits: 0,
                assignment_id: 0,
                max_violations: 3,
                violation_count: 0,
                last_violation_at: 0,
                security_message: "",
                questions: [],
                current_index: 0,
                answers: {},
                time_spent_seconds: {},
                question_started_at: 0,
                result: null,
                timer_id: null,
            };
        },
        async loadAttemptReview(attemptId) {
            if (!attemptId) return;
            this.attemptReview.loading = true;
            try {
                this.attemptReview.data = await this.request("GET", `/webapi/attempts/${attemptId}/review`);
            } catch (error) {
                this.error = error.message;
            } finally {
                this.attemptReview.loading = false;
            }
        },
        reviewAnswerText(payload) {
            if (!payload) return "-";
            if (Array.isArray(payload)) return payload.filter(Boolean).join(", ") || "-";
            const answer = typeof payload === "object" ? payload : { text: payload };
            const text = answer.text;
            if (Array.isArray(text)) return text.filter(Boolean).join(", ") || "-";
            if (text !== undefined && text !== null && String(text).trim()) return String(text).trim();
            const accepted = answer.accepted_answers;
            if (Array.isArray(accepted)) return accepted.filter(Boolean).join(", ") || "-";
            const value = answer.value ?? answer.open_answer ?? answer.label;
            if (value !== undefined && value !== null && String(value).trim()) return String(value).trim();
            const indices = answer.option_indices ?? answer.indices;
            if (Array.isArray(indices) && indices.length) return indices.map((item) => Number(item) + 1).join(", ");
            return "-";
        },
        reviewAnswerScoreLabel(answer) {
            const score = Number(answer?.awarded_points) || 0;
            const max = Math.max(Number(answer?.max_points) || 1, 1);
            return `${score}/${max} pts`;
        },
        safeTestForSession(test) {
            return {
                id: Number(test?.id) || 0,
                topic_name: String(test?.topic_name || ""),
                level_name: String(test?.level_name || ""),
                duration_seconds: Number(test?.duration_seconds) || 0,
                passing_percent: Number(test?.passing_percent) || 0,
                questions_per_attempt: Number(test?.questions_per_attempt) || 0,
                question_count: Number(test?.question_count) || 0,
                max_cheat_violations: Number(test?.max_cheat_violations) || 3,
                assignment_id: Number(test?.assignment_id) || 0,
                course_id: Number(test?.course_id) || 0,
                course_block_id: Number(test?.course_block_id) || 0,
            };
        },
        enterTestMode(test) {
            this.clearNotices();
            const selectedTest = this.safeTestForSession(test);
            if (!selectedTest.id) {
                this.error = "Select a test from the tests page.";
                return;
            }
            this.resetTestSession();
            this.testSession.test = selectedTest;
            this.dashboard.social_dashboard.tests = [];
            this.dashboard.comments_by_test = {};
            this.view = "test";
            window.history.pushState({}, "", "/test");
            this.queueViewAnimation();
        },
        enterAssignmentMode(assignment) {
            const test = {
                ...(assignment?.test_config || {}),
                assignment_id: Number(assignment?.id) || 0,
            };
            this.enterTestMode(test);
        },
        enterLearningAssignment(assignment) {
            if (!assignment) return;
            if (assignment.target_type === "course" && assignment.course?.id) {
                this.openCourse(assignment.course);
                return;
            }
            if (assignment.target_type === "assessment" && assignment.test_config?.id) {
                this.enterTestMode(assignment.test_config);
            }
        },
        courseProgressPercent(course) {
            return Number(course?.progress?.percent_complete || 0);
        },
        courseProgressText(course) {
            const percent = this.courseProgressPercent(course);
            if (percent >= 100) return "Completed";
            if (percent > 0) return `${percent.toFixed(0)}% complete`;
            return "Not started";
        },
        async openCourse(course) {
            const courseId = Number(course?.id) || 0;
            if (!courseId) return;
            this.clearNotices();
            this.courseSession.course_id = courseId;
            this.courseSession.mode = "home";
            this.courseSession.active_block_id = 0;
            this.view = "course";
            window.history.pushState({}, "", this.viewToPath("course"));
            await this.loadCourseDetail(courseId);
            this.resetCourseViewportScroll();
            this.queueViewAnimation();
        },
        async loadCourseDetail(courseId = this.courseSession.course_id) {
            if (!courseId) return;
            this.courseSession.loading = true;
            try {
                const course = await this.request("GET", `/webapi/courses/${courseId}`);
                this.courseSession.course = this.normalizeCourse(course);
                this.courseSession.course_id = Number(course.id) || Number(courseId);
                this.syncCourseBlockResponses();
                if (!this.courseSession.active_block_id) {
                    const first = this.firstAvailableCourseBlock(course);
                    this.courseSession.active_block_id = Number(first?.id) || 0;
                }
                const activeBlock = this.activeCourseBlock();
                if (activeBlock && Number(activeBlock.id) !== Number(this.courseSession.active_block_id)) {
                    this.courseSession.active_block_id = Number(activeBlock.id) || 0;
                }
            } catch (error) {
                this.error = error.message;
                this.courseSession.course = null;
            } finally {
                this.courseSession.loading = false;
            }
        },
        async enrollCourse() {
            const courseId = Number(this.courseSession.course_id) || 0;
            if (!courseId) return;
            this.busy = true;
            try {
                const course = await this.request("POST", `/webapi/courses/${courseId}/enroll`);
                this.courseSession.course = this.normalizeCourse(course);
                this.syncCourseBlockResponses();
                const first = this.firstAvailableCourseBlock(this.courseSession.course);
                this.courseSession.active_block_id = Number(first?.id) || 0;
                this.courseSession.mode = "player";
                await this.loadDashboard();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        continueCourse() {
            if (!this.courseSession.course?.progress || this.courseProgressPercent(this.courseSession.course) <= 0) {
                this.enrollCourse();
                return;
            }
            this.courseSession.mode = "player";
            if (!this.courseSession.active_block_id) {
                const first = this.firstAvailableCourseBlock(this.courseSession.course);
                this.courseSession.active_block_id = Number(first?.id) || 0;
            }
            this.resetCourseViewportScroll();
        },
        resetCourseViewportScroll() {
            this.$nextTick(() => {
                window.scrollTo({ top: 0, left: 0 });
                document.querySelector(".course-outline-scroll")?.scrollTo({ top: 0, left: 0 });
                document.querySelector(".course-block-panel")?.scrollTo({ top: 0, left: 0 });
            });
        },
        firstAvailableCourseBlock(course = this.courseSession.course) {
            for (const chapter of course?.chapters || []) {
                for (const section of chapter.sections || []) {
                    for (const block of section.blocks || []) {
                        if (!block.locked) return block;
                    }
                }
            }
            return null;
        },
        activeCourseBlock() {
            const targetId = Number(this.courseSession.active_block_id) || 0;
            for (const chapter of this.courseSession.course?.chapters || []) {
                for (const section of chapter.sections || []) {
                    for (const block of section.blocks || []) {
                        if (Number(block.id) === targetId) return block;
                    }
                }
            }
            return this.firstAvailableCourseBlock();
        },
        courseLinearBlocks(course = this.courseSession.course) {
            const blocks = [];
            for (const chapter of course?.chapters || []) {
                for (const section of chapter.sections || []) {
                    for (const block of section.blocks || []) {
                        blocks.push({ ...block, chapter_title: chapter.title, section_title: section.title });
                    }
                }
            }
            return blocks;
        },
        courseNavigationBlock(offset) {
            const activeId = Number(this.courseSession.active_block_id) || Number(this.activeCourseBlock()?.id) || 0;
            const blocks = this.courseLinearBlocks();
            const index = blocks.findIndex((block) => Number(block.id) === activeId);
            if (index < 0) return null;
            return blocks[index + offset] || null;
        },
        previousCourseBlock() {
            return this.courseNavigationBlock(-1);
        },
        nextCourseBlock() {
            return this.courseNavigationBlock(1);
        },
        selectPreviousCourseBlock() {
            const block = this.previousCourseBlock();
            if (block) this.selectCourseBlock(block);
        },
        selectNextCourseBlock() {
            const block = this.nextCourseBlock();
            if (block) this.selectCourseBlock(block);
        },
        selectCourseBlock(block) {
            if (!block || block.locked) return;
            this.courseSession.active_block_id = Number(block.id) || 0;
            this.animateCourseBlockChange();
        },
        courseBlockIcon(block) {
            const type = block?.block_type || "";
            if (type === "video") return "bi-play-btn";
            if (type === "image") return "bi-image";
            if (type === "file") return "bi-file-earmark-text";
            if (type === "link") return "bi-link-45deg";
            if (type === "assessment") return "bi-ui-checks";
            if (type === "project") return "bi-clipboard-check";
            if (type === "discussion") return "bi-chat-square-text";
            if (type === "external_tool") return "bi-box-arrow-up-right";
            return "bi-text-paragraph";
        },
        renderedBlockHtml(block) {
            return block?.content?.html || "";
        },
        supplementalBlockHtml(block) {
            const type = String(block?.block_type || "");
            if (["rich_text", "project", "discussion"].includes(type)) return "";
            return this.renderedBlockHtml(block);
        },
        courseBlockSourceUrl(block) {
            return String(block?.asset?.url || block?.external_url || "").trim();
        },
        courseVideoInfo(blockOrUrl) {
            const isUrl = typeof blockOrUrl === "string";
            const source = isUrl ? String(blockOrUrl || "").trim() : this.courseBlockSourceUrl(blockOrUrl);
            const hasUploadedAsset = !isUrl && Boolean(blockOrUrl?.asset?.url);
            const empty = {
                mode: "missing",
                provider: "",
                directUrl: "",
                embedUrl: "",
                externalUrl: "",
                thumbnailUrl: "",
                actionLabel: "Open video",
            };
            if (!source) return empty;
            if (hasUploadedAsset || /\.(mp4|webm|ogg)([#?].*)?$/i.test(source)) {
                return { ...empty, mode: "direct", provider: "Video file", directUrl: source };
            }
            try {
                const url = new URL(source, window.location.origin);
                const host = url.hostname.replace(/^www\./, "").toLowerCase();
                let videoId = "";
                if (host === "youtu.be") {
                    videoId = url.pathname.split("/").filter(Boolean)[0] || "";
                } else if (host.endsWith("youtube.com") || host.endsWith("youtube-nocookie.com")) {
                    if (url.pathname.startsWith("/embed/")) videoId = url.pathname.split("/").filter(Boolean)[1] || "";
                    else if (url.pathname.startsWith("/shorts/")) videoId = url.pathname.split("/").filter(Boolean)[1] || "";
                    else videoId = url.searchParams.get("v") || "";
                }
                if (videoId) {
                    const safeId = encodeURIComponent(videoId);
                    return {
                        ...empty,
                        mode: "external",
                        provider: "YouTube",
                        externalUrl: `https://www.youtube.com/watch?v=${safeId}`,
                        thumbnailUrl: `https://img.youtube.com/vi/${safeId}/hqdefault.jpg`,
                        actionLabel: "Watch on YouTube",
                    };
                }
                if (host.endsWith("vimeo.com")) {
                    const vimeoId = url.pathname.split("/").filter(Boolean).find((part) => /^\d+$/.test(part));
                    if (vimeoId) {
                        return {
                            ...empty,
                            mode: "embed",
                            provider: "Vimeo",
                            embedUrl: `https://player.vimeo.com/video/${encodeURIComponent(vimeoId)}`,
                            externalUrl: source,
                        };
                    }
                }
            } catch (_error) {
                return { ...empty, mode: "external", provider: "External video", externalUrl: source };
            }
            return { ...empty, mode: "external", provider: "External video", externalUrl: source };
        },
        courseVideoEmbedUrl(blockOrUrl) {
            return this.courseVideoInfo(blockOrUrl).embedUrl || "";
        },
        courseDirectVideoUrl(block) {
            return this.courseVideoInfo(block).directUrl || "";
        },
        courseExternalVideoUrl(blockOrUrl) {
            return this.courseVideoInfo(blockOrUrl).externalUrl || "";
        },
        courseVideoThumbnailUrl(blockOrUrl) {
            return this.courseVideoInfo(blockOrUrl).thumbnailUrl || "";
        },
        courseVideoProviderLabel(blockOrUrl) {
            return this.courseVideoInfo(blockOrUrl).provider || "External video";
        },
        courseVideoActionLabel(blockOrUrl) {
            return this.courseVideoInfo(blockOrUrl).actionLabel || "Open video";
        },
        courseBlockStrictTrackingEnabled(block) {
            return Boolean(block?.strict_media);
        },
        shouldReportCourseActivityViolation(block) {
            return Boolean(block?.id && this.courseBlockStrictTrackingEnabled(block) && block?.progress?.status !== "completed");
        },
        canShowManualCourseComplete(block) {
            const type = block?.block_type;
            if (["assessment", "project", "discussion"].includes(type)) return false;
            if (type === "video") return false;
            return true;
        },
        syncCourseBlockResponses() {
            const responses = { ...(this.courseSession.block_responses || {}) };
            for (const block of this.courseLinearBlocks(this.courseSession.course)) {
                const saved = block?.progress?.response_text;
                if (saved && responses[block.id] === undefined) responses[block.id] = saved;
            }
            this.courseSession.block_responses = responses;
        },
        courseBlockResponse(block) {
            const blockId = Number(block?.id) || 0;
            if (!blockId) return "";
            return String(this.courseSession.block_responses?.[blockId] ?? block?.progress?.response_text ?? "");
        },
        setCourseBlockResponse(block, value) {
            const blockId = Number(block?.id) || 0;
            if (!blockId) return;
            this.courseSession.block_responses = {
                ...(this.courseSession.block_responses || {}),
                [blockId]: String(value || ""),
            };
        },
        async submitCourseBlockResponse(block) {
            const responseText = this.courseBlockResponse(block).trim();
            if (!responseText) {
                this.error = block?.block_type === "discussion" ? "Write a response before posting." : "Add a submission before marking the project complete.";
                return;
            }
            await this.completeCourseBlock(block, 100, { response_text: responseText });
        },
        async completeCourseBlock(block, progressPercent = 100, extra = {}) {
            if (!block || block.locked) return;
            this.busy = true;
            try {
                const course = await this.request("POST", `/webapi/courses/${this.courseSession.course_id}/blocks/${block.id}/progress`, {
                    progress_percent: progressPercent,
                    media_position_seconds: Number(extra.media_position_seconds) || 0,
                    media_duration_seconds: Number(extra.media_duration_seconds) || 0,
                    response_text: extra.response_text ?? null,
                    completed: true,
                    violation_reason: extra.violation_reason || null,
                });
                this.courseSession.course = this.normalizeCourse(course);
                this.syncCourseBlockResponses();
                await this.loadDashboard();
                this.animateCourseBlockChange();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async markCourseVideoWatched(block) {
            if (!block?.id) return;
            const info = this.courseVideoInfo(block);
            const threshold = Math.max(Math.min(Number(block.completion_threshold_percent) || 95, 100), 1);
            await this.completeCourseBlock(block, 100, {
                media_position_seconds: info.mode === "external" ? threshold : 0,
                media_duration_seconds: info.mode === "external" ? 100 : 0,
            });
        },
        async reportCourseActivityViolation(block, reason) {
            if (!this.shouldReportCourseActivityViolation(block)) return;
            try {
                const course = await this.request("POST", `/webapi/courses/${this.courseSession.course_id}/blocks/${block.id}/progress`, {
                    progress_percent: Number(block.progress?.progress_percent || 0),
                    media_position_seconds: Number(block.progress?.media_position_seconds || 0),
                    media_duration_seconds: Number(block.progress?.media_duration_seconds || 0),
                    completed: false,
                    violation_reason: reason,
                });
                this.courseSession.course = this.normalizeCourse(course);
            } catch (error) {
                this.error = error.message;
            }
        },
        async startCourseAssessment(block) {
            if (!block?.test_config) return;
            this.enterTestMode({
                ...block.test_config,
                course_id: Number(this.courseSession.course_id),
                course_block_id: Number(block.id),
            });
            await this.startWebTest(this.testSession.test);
        },
        startTestTimer() {
            this.clearTestTimer();
            this.testSession.timer_id = window.setInterval(() => {
                if (!this.testSession.active || this.testSession.result) {
                    this.clearTestTimer();
                    return;
                }
                if (this.testSession.remaining_seconds <= 0) {
                    this.clearTestTimer();
                    this.submitWebTest(true, "timer");
                    return;
                }
                this.testSession.remaining_seconds -= 1;
            }, 1000);
        },
        async startWebTest(test = this.testSession.test) {
            this.clearNotices();
            const selectedTest = this.safeTestForSession(test);
            if (!selectedTest.id) {
                this.error = "Select a test from the tests page.";
                return;
            }
            this.resetTestSession();
            this.testSession.test = selectedTest;
            this.testSession.loading = true;
            this.busy = true;
            try {
                const assignmentSuffix = selectedTest.assignment_id ? `?assignment_id=${selectedTest.assignment_id}` : "";
                const payload = selectedTest.course_id && selectedTest.course_block_id
                    ? await this.request("POST", `/webapi/courses/${selectedTest.course_id}/assessment-blocks/${selectedTest.course_block_id}/start`)
                    : await this.request("POST", `/webapi/tests/start/${selectedTest.id}${assignmentSuffix}`);
                this.testSession = {
                    active: true,
                    loading: false,
                    submitting: false,
                    submit_confirm_open: false,
                    test: selectedTest,
                    attempt_id: Number(payload.attempt_id),
                    duration_seconds: Number(payload.duration_seconds) || 0,
                    remaining_seconds: Number(payload.duration_seconds) || 0,
                    passing_percent: Number(payload.passing_percent) || 0,
                    remaining_credits: Number(payload.remaining_credits) || 0,
                    assignment_id: Number(payload.assignment_id) || Number(selectedTest.assignment_id) || 0,
                    max_violations: Number(payload.max_cheat_violations) || 3,
                    violation_count: 0,
                    last_violation_at: 0,
                    security_message: "Secure mode active. Keep this window focused until you submit.",
                    questions: payload.questions || [],
                    current_index: 0,
                    answers: {},
                    time_spent_seconds: {},
                    question_started_at: Date.now(),
                    result: null,
                    timer_id: null,
                };
                this.dashboard.social_dashboard.tests = [];
                this.dashboard.comments_by_test = {};
                this.view = "test";
                if (window.location.pathname !== "/test") {
                    window.history.pushState({}, "", "/test");
                }
                this.startTestTimer();
                this.queueViewAnimation();
                this.animateTestStartSequence();
            } catch (error) {
                this.error = error.message;
                this.testSession.loading = false;
            } finally {
                this.busy = false;
            }
        },
        isOpenQuestion(question) {
            return question?.question_type === "open_question";
        },
        isMultipleQuestion(question) {
            return question?.question_type === "multiple_choice";
        },
        testAnswer(question) {
            if (!question) return undefined;
            return this.testSession.answers[question.id];
        },
        isSingleAnswerSelected(question, optionIndex) {
            return Number(this.testAnswer(question)) === Number(optionIndex);
        },
        isMultipleAnswerSelected(question, optionIndex) {
            const answer = this.testAnswer(question);
            return Array.isArray(answer) && answer.includes(optionIndex);
        },
        setSingleAnswer(question, optionIndex) {
            if (!question) return;
            this.testSession.answers[question.id] = optionIndex;
            this.animateTestOptionSelection(question.id, optionIndex, true);
            this.animateTestAnswerProgress(question.id);
        },
        toggleMultipleAnswer(question, optionIndex, checked) {
            if (!question) return;
            const current = new Set(Array.isArray(this.testSession.answers[question.id]) ? this.testSession.answers[question.id] : []);
            if (checked) current.add(optionIndex);
            else current.delete(optionIndex);
            this.testSession.answers[question.id] = Array.from(current).sort((a, b) => a - b);
            this.animateTestOptionSelection(question.id, optionIndex, checked);
            this.animateTestAnswerProgress(question.id);
        },
        openAnswerValue(question) {
            return String(this.testSession.answers[question?.id] || "");
        },
        setOpenAnswer(question, value) {
            if (!question) return;
            const hadAnswer = String(this.testSession.answers[question.id] || "").trim().length > 0;
            this.testSession.answers[question.id] = String(value || "");
            const hasAnswer = String(value || "").trim().length > 0;
            if (hasAnswer !== hadAnswer) this.animateTestAnswerProgress(question.id);
        },
        async reportTestViolation(reason) {
            if (!this.testSession.active || this.testSession.result || this.testSession.submitting || !this.testSession.attempt_id) return;
            const now = Date.now();
            if (now - Number(this.testSession.last_violation_at || 0) < 1400) return;
            this.testSession.last_violation_at = now;
            try {
                const data = await this.request("POST", `/webapi/tests/violation/${this.testSession.attempt_id}`, {
                    reason,
                });
                this.testSession.violation_count = Number(data.violations) || this.testSession.violation_count;
                this.testSession.max_violations = Number(data.max_violations) || this.testSession.max_violations;
                if (data.failed && data.result) {
                    this.clearTestTimer();
                    this.testSession.active = false;
                    this.testSession.result = data.result;
                    this.testSession.security_message = "Attempt failed because secure mode was violated.";
                    await this.loadDashboard();
                    this.error = "Attempt failed because secure mode was violated.";
                    return;
                }
                this.testSession.security_message = `Secure mode warning ${this.testSession.violation_count}/${this.testSession.max_violations}. Keep the test window focused.`;
            } catch (error) {
                this.testSession.security_message = "Secure mode could not verify this action.";
            }
        },
        handleTestVisibilityChange() {
            if (document.hidden) {
                this.reportTestViolation("tab_hidden");
                if (this.view === "course") {
                    const block = this.activeCourseBlock();
                    if (this.shouldReportCourseActivityViolation(block)) this.reportCourseActivityViolation(block, "tab_hidden");
                }
            }
        },
        handleTestWindowBlur() {
            this.reportTestViolation("window_blur");
            if (this.view === "course") {
                const block = this.activeCourseBlock();
                if (this.shouldReportCourseActivityViolation(block)) this.reportCourseActivityViolation(block, "window_blur");
            }
        },
        handleTestPageHide() {
            if (!this.testSession.active || this.testSession.result || !this.testSession.attempt_id) return;
            try {
                const body = JSON.stringify({ reason: "page_leave" });
                if (navigator.sendBeacon) {
                    navigator.sendBeacon(`/webapi/tests/violation/${this.testSession.attempt_id}`, new Blob([body], { type: "application/json" }));
                } else {
                    fetch(`/webapi/tests/violation/${this.testSession.attempt_id}`, {
                        method: "POST",
                        credentials: "same-origin",
                        headers: { "Content-Type": "application/json" },
                        body,
                        keepalive: true,
                    });
                }
            } catch (_err) {
                // Best-effort report while the page is leaving.
            }
        },
        handleBlockedTestAction(event) {
            if (!this.testSession.active || this.testSession.result) return;
            event.preventDefault();
            this.reportTestViolation(event.type);
        },
        closeTopModal() {
            if (this.admin.confirmModalOpen) {
                this.closeConfirmModal();
                return true;
            }
            if (this.admin.access?.modalOpen) {
                this.closeAccessModal();
                return true;
            }
            if (this.admin.csvImport?.open) {
                this.closeCsvImport();
                return true;
            }
            if (this.admin.groupModalOpen) {
                this.closeGroupModal();
                return true;
            }
            if (this.admin.assignmentModalOpen) {
                this.closeAssignmentModal();
                return true;
            }
            if (this.admin.questionModalOpen) {
                this.closeQuestionModal();
                return true;
            }
            if (this.admin.batchModalOpen) {
                this.closeBatchModal();
                return true;
            }
            if (this.admin.sectionModalOpen) {
                this.closeSectionModal();
                return true;
            }
            if (this.admin.testModalOpen) {
                this.closeTestModal();
                return true;
            }
            if (this.admin.userModalOpen) {
                this.closeUserModal();
                return true;
            }
            if (this.resultsModal.open) {
                this.closeResults();
                return true;
            }
            if (this.testSession.submit_confirm_open) {
                this.closeSubmitConfirm();
                return true;
            }
            return false;
        },
        handleGlobalKeydown(event) {
            if (event.key === "Escape" || event.key === "Esc") {
                if (this.closeTopModal()) {
                    event.preventDefault();
                    event.stopPropagation();
                    return;
                }
            }
            this.handleTestKeydown(event);
        },
        handleTestKeydown(event) {
            if (!this.testSession.active || this.testSession.result) return;
            const key = String(event.key || "").toLowerCase();
            const blocked =
                key === "f12" ||
                (event.ctrlKey && event.shiftKey && ["i", "j", "c"].includes(key)) ||
                (event.ctrlKey && ["l", "r", "u", "s", "p"].includes(key)) ||
                (event.metaKey && ["l", "r", "u", "s", "p"].includes(key));
            if (blocked) {
                event.preventDefault();
                this.reportTestViolation(`blocked_key_${key}`);
            }
        },
        recordQuestionTime() {
            const question = this.testCurrentQuestion;
            if (!question || !this.testSession.question_started_at) return;
            const elapsed = Math.max(Math.round((Date.now() - this.testSession.question_started_at) / 1000), 0);
            if (!elapsed) return;
            const current = Number(this.testSession.time_spent_seconds?.[question.id]) || 0;
            this.testSession.time_spent_seconds[question.id] = current + elapsed;
            this.testSession.question_started_at = Date.now();
        },
        goToTestQuestion(index) {
            if (index < 0 || index >= this.testSession.questions.length) return;
            this.recordQuestionTime();
            this.testSession.current_index = index;
            this.testSession.question_started_at = Date.now();
            this.animateTestQuestionChange();
        },
        openSubmitConfirm() {
            if (!this.testSession.active || this.testSession.submitting || this.testSession.result) return;
            this.testSession.submit_confirm_open = true;
        },
        closeSubmitConfirm() {
            if (this.testSession.submitting) return;
            this.testSession.submit_confirm_open = false;
        },
        async submitWebTest(skipConfirmation = false, reason = "manual") {
            if (!this.testSession.active || this.testSession.submitting || this.testSession.result) return;
            if (!skipConfirmation) {
                this.openSubmitConfirm();
                return;
            }
            this.clearNotices();
            this.recordQuestionTime();
            this.testSession.submit_confirm_open = false;
            this.testSession.submitting = true;
            this.busy = true;
            try {
                const result = await this.request("POST", `/webapi/tests/submit/${this.testSession.attempt_id}`, {
                    answers: this.testSession.answers,
                    time_spent_seconds: this.testSession.time_spent_seconds,
                });
                this.clearTestTimer();
                this.testSession.result = result;
                this.testSession.active = false;
                await this.loadAttemptReview(result.attempt_id);
                if (this.testSession.test?.course_id) {
                    await this.loadCourseDetail(this.testSession.test.course_id);
                }
                await this.loadDashboard();
                this.queueViewAnimation();
                this.success = reason === "timer" ? "Time is up. Test submitted." : "Test submitted.";
            } catch (error) {
                this.error = error.message;
                if (reason !== "timer") this.startTestTimer();
            } finally {
                this.testSession.submitting = false;
                this.busy = false;
            }
        },
        async abandonWebTest() {
            if (!this.testSession.active || this.testSession.submitting || this.testSession.result || !this.testSession.attempt_id) return;
            if (!window.confirm("Abandon this test attempt? It will count as abandoned and cannot be resumed.")) return;
            this.clearNotices();
            this.recordQuestionTime();
            this.testSession.submitting = true;
            this.busy = true;
            try {
                const result = await this.request("POST", `/webapi/tests/abandon/${this.testSession.attempt_id}`, {
                    reason: "learner_abandoned",
                    time_spent_seconds: this.testSession.time_spent_seconds,
                });
                this.clearTestTimer();
                this.testSession.result = result;
                this.testSession.active = false;
                if (this.testSession.test?.course_id) {
                    await this.loadCourseDetail(this.testSession.test.course_id);
                }
                await this.loadDashboard();
                this.queueViewAnimation();
                this.success = "Test attempt abandoned.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.testSession.submitting = false;
                this.busy = false;
            }
        },
        selectAdminTest(testConfigId) {
            this.admin.selectedTestConfigId = Number(testConfigId) || 0;
            this.clearSelectedQuestions();
            this.refreshTestAccess();
        },
        async selectAdminTab(tab) {
            this.admin.activeTab = tab;
            if (tab === "users" && this.admin.selectedUserId && !this.admin.selectedUserStats) {
                await this.selectUser({ silent: true });
            }
            if (tab === "analytics" && !this.admin.analytics.length) {
                await this.loadQuestionAnalytics();
            }
            if (tab === "assignments" && !this.admin.assignmentForm.test_config_id) {
                this.prepareAssignmentForm();
            }
            if (tab === "courses" && !this.admin.courseModalOpen) {
                if (this.activeAdminCourse) this.prepareCourseForm(this.activeAdminCourse);
                else this.clearCourseEditor();
                this.prepareCourseLaunchForm(this.activeAdminCourse || null);
                await this.setCourseBuilderTab(this.admin.courseBuilderTab);
            }
        },
        async selectAdminUser(userId) {
            this.admin.selectedUserId = Number(userId) || 0;
            this.admin.selectedUserAttemptId = 0;
            await this.selectUser({ silent: true });
        },
        selectAdminUserRecord(attemptId) {
            this.admin.selectedUserAttemptId = Number(attemptId) || 0;
        },
        sectionQuestions(sectionId) {
            const targetId = Number(sectionId);
            return this.activeAdminTestQuestions
                .filter((question) => Number(question.section_id) === targetId)
                .sort((a, b) => Number(a.id) - Number(b.id));
        },
        sectionQuestionCount(section) {
            return this.sectionQuestions(section?.id).length;
        },
        sectionDrawText(section) {
            const count = this.sectionQuestionCount(section);
            const draw = Number(section?.questions_per_attempt) || 0;
            if (!count) return "0 questions";
            if (!draw) return `All ${count}`;
            return `Draw ${Math.min(draw, count)}/${count}`;
        },
        isQuestionSelected(questionId) {
            return this.admin.selectedQuestionIds.includes(Number(questionId));
        },
        toggleQuestionSelection(questionId, checked) {
            const id = Number(questionId);
            const selected = new Set(this.admin.selectedQuestionIds.map((item) => Number(item)));
            if (checked) selected.add(id);
            else selected.delete(id);
            this.admin.selectedQuestionIds = Array.from(selected).sort((a, b) => a - b);
        },
        toggleSectionSelection(section, checked) {
            const selected = new Set(this.admin.selectedQuestionIds.map((item) => Number(item)));
            for (const question of this.sectionQuestions(section?.id)) {
                if (checked) selected.add(Number(question.id));
                else selected.delete(Number(question.id));
            }
            this.admin.selectedQuestionIds = Array.from(selected).sort((a, b) => a - b);
        },
        isSectionFullySelected(section) {
            const questions = this.sectionQuestions(section?.id);
            return Boolean(questions.length) && questions.every((question) => this.isQuestionSelected(question.id));
        },
        sectionSelectedQuestionCount(section) {
            const selected = new Set(this.admin.selectedQuestionIds.map((item) => Number(item)));
            return this.sectionQuestions(section?.id).filter((question) => selected.has(Number(question.id))).length;
        },
        isAdminSectionCollapsed(section) {
            const id = Number(section?.id) || 0;
            return Boolean(id) && this.admin.collapsedSectionIds.includes(id);
        },
        toggleAdminSectionCollapse(section) {
            const id = Number(section?.id) || 0;
            if (!id) return;
            const collapsed = new Set(this.admin.collapsedSectionIds.map((item) => Number(item)));
            if (collapsed.has(id)) collapsed.delete(id);
            else collapsed.add(id);
            this.admin.collapsedSectionIds = Array.from(collapsed).sort((a, b) => a - b);
        },
        setAllAdminSectionsCollapsed(collapsed) {
            if (!collapsed) {
                this.admin.collapsedSectionIds = [];
                return;
            }
            this.admin.collapsedSectionIds = this.activeAdminTestSections
                .map((section) => Number(section.id) || 0)
                .filter(Boolean)
                .sort((a, b) => a - b);
        },
        pruneAdminCollapsedSections() {
            const validSectionIds = new Set((this.admin.sections || []).map((section) => Number(section.id)).filter(Boolean));
            this.admin.collapsedSectionIds = this.admin.collapsedSectionIds
                .map((item) => Number(item) || 0)
                .filter((id) => validSectionIds.has(id))
                .sort((a, b) => a - b);
        },
        clearSelectedQuestions() {
            this.admin.selectedQuestionIds = [];
        },
        optionLetter(index) {
            return String.fromCharCode(65 + Number(index));
        },
        scoreTotal(item) {
            return Math.max(Number(item?.max_score || item?.total_questions) || 0, 1);
        },
        scoreLabel(item) {
            if (item?.abandoned) return "Abandoned";
            if (item?.disqualified) return "Disqualified";
            return `${Number(item?.score) || 0}/${this.scoreTotal(item)}`;
        },
        resultStatusText(item) {
            if (item?.abandoned) return "Abandoned";
            if (item?.disqualified) return "Disqualified";
            return item?.passed ? "Passed" : "Failed";
        },
        resultChipClass(item) {
            if (item?.abandoned) return "abandoned";
            if (item?.disqualified) return "dq";
            return item?.passed ? "pass" : "fail";
        },
        adminAttemptStatusText(item) {
            const status = String(item?.status || "");
            if (status === "in_progress") return "In progress";
            if (status === "abandoned" || item?.abandoned) return "Abandoned";
            if (item?.disqualified) return "Disqualified";
            return item?.passed ? "Passed" : "Failed";
        },
        adminAttemptChipClass(item) {
            const status = String(item?.status || "");
            if (status === "in_progress") return "neutral";
            if (status === "abandoned" || item?.abandoned) return "abandoned";
            if (item?.disqualified) return "dq";
            return item?.passed ? "pass" : "fail";
        },
        adminAttemptScoreLabel(item) {
            if (!item) return "-";
            if (item.abandoned) return "Abandoned";
            if (item.disqualified) return "Disqualified";
            return `${Number(item.score) || 0}/${this.scoreTotal(item)}`;
        },
        adminAttemptPercent(item) {
            if (!item) return "0.00";
            if (item.abandoned) return "0.00";
            if (Number.isFinite(Number(item.success_percent))) {
                return Number(item.success_percent).toFixed(2);
            }
            const total = this.scoreTotal(item);
            return (((Number(item.score) || 0) / total) * 100).toFixed(2);
        },
        adminAttemptDuration(item) {
            if (!item?.started_at) return "-";
            const started = new Date(item.started_at);
            const ended = item.ended_at ? new Date(item.ended_at) : new Date();
            const seconds = Math.max(Math.floor((ended.getTime() - started.getTime()) / 1000), 0);
            const minutes = Math.floor(seconds / 60);
            const remainder = seconds % 60;
            if (minutes >= 60) {
                const hours = Math.floor(minutes / 60);
                const minuteRemainder = minutes % 60;
                return `${hours}h ${minuteRemainder}m`;
            }
            return `${minutes}m ${String(remainder).padStart(2, "0")}s`;
        },
        questionTypeLabel(type) {
            const labels = {
                true_false: "True/False",
                multiple_choice: "Multiple choice",
                one_answer: "One answer",
                open_question: "Open question",
            };
            return labels[type] || "One answer";
        },
        questionUsesOptions(type = this.admin.questionForm.question_type) {
            return type !== "open_question";
        },
        questionUsesAcceptedAnswers(type = this.admin.questionForm.question_type) {
            return type === "open_question";
        },
        questionAllowsMultipleCorrect(type = this.admin.questionForm.question_type) {
            return type === "multiple_choice";
        },
        questionOptionsLocked(type = this.admin.questionForm.question_type) {
            return type === "true_false";
        },
        getQuestionCorrectIndices(question) {
            if (Array.isArray(question?.correct_indices) && question.correct_indices.length) {
                return Array.from(
                    new Set(
                        question.correct_indices
                            .map((item) => Number(item))
                            .filter((item) => Number.isInteger(item) && item >= 0),
                    ),
                ).sort((a, b) => a - b);
            }
            if (Number.isInteger(question?.correct_index) && question.correct_index >= 0) {
                return [Number(question.correct_index)];
            }
            return [];
        },
        questionCorrectText(question) {
            if (question?.question_type === "open_question") {
                const answers = Array.isArray(question?.accepted_answers) ? question.accepted_answers : [];
                return answers.length ? answers.join(", ") : "-";
            }
            const options = Array.isArray(question?.options) ? question.options : [];
            const indices = this.getQuestionCorrectIndices(question);
            if (!indices.length) return "-";
            const labels = indices.map((index) => options[index] || `Option ${this.optionLetter(index)}`);
            return labels.join(", ");
        },
        questionScoreText(question) {
            const points = Math.max(Number(question?.points) || 1, 1);
            return `${points} ${points === 1 ? "pt" : "pts"}`;
        },
        questionOptionCountText(question) {
            if (question?.question_type === "open_question") return "Open response";
            const count = Array.isArray(question?.options) ? question.options.length : 0;
            return `${count} ${count === 1 ? "option" : "options"}`;
        },
        resetAdminTestForm() {
            this.admin.testForm = {
                id: 0,
                topic_name: "",
                level_name: "",
                duration_minutes: 15,
                passing_percent: 60,
                questions_per_attempt: 0,
                shuffle_options: true,
                max_cheat_violations: 3,
                is_active: false,
                status: "draft",
                review_show_section_breakdown: true,
                review_show_wrong_answers: true,
                review_show_correct_answers: true,
                review_show_open_answers: true,
                review_show_time_spent: true,
                certificate_enabled: false,
                badge_enabled: false,
                badge_threshold_percent: 90,
                badge_asset: "",
                badge_asset_name: "",
                assessment_visibility: "public",
            };
        },
        openCreateTestMode() {
            this.admin.testFormMode = "create";
            this.resetAdminTestForm();
            this.admin.testModalOpen = true;
        },
        openUpdateTestMode() {
            if (!this.admin.test_configs.length) {
                this.error = "No tests available to update.";
                return;
            }
            const target = this.activeAdminTestConfig || this.admin.test_configs[0];
            this.prepareEditTest(target);
            this.admin.testModalOpen = true;
        },
        closeTestModal() {
            this.admin.testModalOpen = false;
        },
        openCreateUserMode() {
            this.admin.userFormMode = "create";
            this.admin.createUser = {
                username: "",
                email: "",
                password: "",
                role: "user",
                credits: 0,
            };
            this.admin.userModalOpen = true;
        },
        async openUpdateUserMode() {
            const target = this.activeAdminUser;
            if (!target) {
                this.error = "No users available to edit.";
                return;
            }
            this.admin.userFormMode = "update";
            this.admin.selectedUserId = Number(target.id) || 0;
            await this.selectUser({ silent: true });
            if (this.admin.selectedUserStats) {
                this.admin.userModalOpen = true;
            }
        },
        closeUserModal() {
            this.admin.userModalOpen = false;
        },
        prepareEditTest(config) {
            this.admin.testFormMode = "update";
            this.selectAdminTest(config.id);
            this.admin.testForm = {
                id: config.id,
                topic_name: config.topic_name,
                level_name: config.level_name,
                duration_minutes: Number(config.duration_minutes),
                passing_percent: Number(config.passing_percent),
                questions_per_attempt: Number(config.questions_per_attempt) || 0,
                shuffle_options: Boolean(config.shuffle_options),
                max_cheat_violations: Number(config.max_cheat_violations) || 3,
                is_active: Boolean(config.is_active),
                status: config.status || (config.is_active ? "active" : "inactive"),
                review_show_section_breakdown: config.review_show_section_breakdown !== false,
                review_show_wrong_answers: config.review_show_wrong_answers !== false,
                review_show_correct_answers: config.review_show_correct_answers !== false,
                review_show_open_answers: config.review_show_open_answers !== false,
                review_show_time_spent: config.review_show_time_spent !== false,
                certificate_enabled: Boolean(config.certificate_enabled),
                badge_enabled: Boolean(config.badge_enabled),
                badge_threshold_percent: Number(config.badge_threshold_percent) || 90,
                badge_asset: config.badge_asset || "",
                badge_asset_name: config.badge_asset ? "Uploaded SVG" : "",
                assessment_visibility: config.assessment_visibility || "public",
            };
        },
        triggerBadgeSvgUpload() {
            this.$refs.badgeSvgInput?.click();
        },
        sanitizeBadgeSvg(rawSvg) {
            const raw = String(rawSvg || "").trim();
            if (!raw || !raw.toLowerCase().includes("<svg")) return "";
            const parser = new DOMParser();
            const documentNode = parser.parseFromString(raw, "image/svg+xml");
            if (documentNode.querySelector("parsererror")) return "";
            const root = documentNode.documentElement;
            if (!root || root.tagName.toLowerCase() !== "svg") return "";
            root.querySelectorAll("script, foreignObject, iframe, object, embed").forEach((node) => node.remove());
            root.querySelectorAll("*").forEach((node) => {
                for (const attribute of Array.from(node.attributes)) {
                    const name = attribute.name.toLowerCase();
                    const value = String(attribute.value || "").trim().toLowerCase();
                    if (name.startsWith("on") || value.includes("javascript:") || value.startsWith("data:text/html")) {
                        node.removeAttribute(attribute.name);
                    }
                }
            });
            return new XMLSerializer().serializeToString(root);
        },
        handleBadgeSvgUpload(event) {
            const input = event?.target;
            const file = input?.files?.[0];
            if (!file) return;
            const fileName = String(file.name || "");
            const lowerName = fileName.toLowerCase();
            const fileType = String(file.type || "").toLowerCase();
            if (!lowerName.endsWith(".svg") && fileType !== "image/svg+xml") {
                this.error = "Upload an SVG file.";
                input.value = "";
                return;
            }
            if (file.size > 200 * 1024) {
                this.error = "Badge SVG must be 200 KB or smaller.";
                input.value = "";
                return;
            }
            const reader = new FileReader();
            reader.onload = () => {
                const sanitized = this.sanitizeBadgeSvg(reader.result);
                if (!sanitized) {
                    this.error = "The selected SVG could not be read.";
                    input.value = "";
                    return;
                }
                this.admin.testForm.badge_asset = sanitized;
                this.admin.testForm.badge_asset_name = fileName;
                this.clearNotices();
            };
            reader.onerror = () => {
                this.error = "The selected SVG could not be read.";
                input.value = "";
            };
            reader.readAsText(file);
        },
        removeBadgeSvgUpload() {
            this.admin.testForm.badge_asset = "";
            this.admin.testForm.badge_asset_name = "";
            if (this.$refs.badgeSvgInput) {
                this.$refs.badgeSvgInput.value = "";
            }
        },
        resetSectionForm(config = this.activeAdminTestConfig) {
            const nextPosition = this.activeAdminTestSections.length + 1;
            this.admin.sectionForm = {
                id: 0,
                test_config_id: Number(config?.id) || 0,
                title: "",
                questions_per_attempt: 0,
                shuffle_questions: true,
                position: nextPosition,
            };
        },
        openAddSectionModal(config = this.activeAdminTestConfig) {
            if (!config) return;
            this.admin.sectionModalMode = "create";
            this.resetSectionForm(config);
            this.admin.sectionModalOpen = true;
        },
        openEditSectionModal(section) {
            if (!section) return;
            this.admin.sectionModalMode = "edit";
            this.admin.sectionForm = {
                id: Number(section.id) || 0,
                test_config_id: Number(section.test_config_id) || Number(this.activeAdminTestConfig?.id) || 0,
                title: String(section.title || ""),
                questions_per_attempt: Number(section.questions_per_attempt) || 0,
                shuffle_questions: Boolean(section.shuffle_questions),
                position: Number(section.position) || 1,
            };
            this.admin.sectionModalOpen = true;
        },
        closeSectionModal() {
            this.admin.sectionModalOpen = false;
        },
        openBatchModal() {
            if (!this.admin.selectedQuestionIds.length) return;
            this.admin.batchForm = {
                section_id: 0,
                points: "",
            };
            this.admin.batchModalOpen = true;
        },
        closeBatchModal() {
            this.admin.batchModalOpen = false;
        },
        openConfirmModal(title, message, action) {
            this.admin.confirmModal = { title, message, action };
            this.admin.confirmModalOpen = true;
        },
        closeConfirmModal() {
            this.admin.confirmModalOpen = false;
            this.admin.confirmModal = { title: "", message: "", action: "" };
        },
        async confirmModalAction() {
            const { action } = this.admin.confirmModal;
            this.closeConfirmModal();
            if (action === "delete-test") {
                await this.deleteAdminTest();
                return;
            }
            if (action === "delete-user") {
                await this.deleteAdminUser();
                return;
            }
            if (action === "delete-question") {
                await this.deleteAdminQuestion();
                return;
            }
            if (action === "delete-section") {
                await this.deleteAdminSection();
                return;
            }
            if (action === "delete-course-section") {
                await this.deleteCourseSection();
                return;
            }
            if (action === "delete-selected-questions") {
                await this.deleteSelectedQuestions();
            }
        },
        requestDeleteAdminTest() {
            const target = this.activeAdminTestConfig;
            if (!target) return;
            this.openConfirmModal(
                "Delete Test",
                `Delete "${target.topic_name} - ${target.level_name}"? This action cannot be undone.`,
                "delete-test",
            );
        },
        requestDeleteAdminUser() {
            const target = this.activeAdminUser;
            if (!target) return;
            this.openConfirmModal(
                "Delete User",
                `Delete user "${target.username}"? This action cannot be undone.`,
                "delete-user",
            );
        },
        requestDeleteAdminQuestion() {
            if (!this.admin.questionForm.id) return;
            this.openConfirmModal(
                "Delete Question",
                "Delete this question? This action cannot be undone.",
                "delete-question",
            );
        },
        requestDeleteAdminSection(section) {
            if (!section) return;
            this.admin.sectionModalMode = "edit";
            this.admin.sectionForm = {
                id: Number(section.id) || 0,
                test_config_id: Number(section.test_config_id) || Number(this.activeAdminTestConfig?.id) || 0,
                title: String(section.title || ""),
                questions_per_attempt: Number(section.questions_per_attempt) || 0,
                shuffle_questions: Boolean(section.shuffle_questions),
                position: Number(section.position) || 1,
            };
            this.openConfirmModal(
                "Delete Section",
                `Delete "${section.title}"? Questions will move into the next section.`,
                "delete-section",
            );
        },
        requestDeleteCourseSection(section) {
            const sectionId = Number(section?.id) || 0;
            if (!sectionId) return;
            this.admin.courseSectionEditForm = {
                id: sectionId,
                title: String(section.title || ""),
                description: String(section.description || ""),
                estimated_minutes: Number(section.estimated_minutes) || 0,
                position: Number(section.position) || "",
            };
            this.openConfirmModal(
                "Delete Course Section",
                `Delete "${this.admin.courseSectionEditForm.title || "this section"}" and all content items inside it? This action cannot be undone.`,
                "delete-course-section",
            );
        },
        requestDeleteSelectedQuestions() {
            if (!this.admin.selectedQuestionIds.length) return;
            this.openConfirmModal(
                "Delete Selected Questions",
                `Delete ${this.admin.selectedQuestionIds.length} selected questions? This action cannot be undone.`,
                "delete-selected-questions",
            );
        },
        setQuestionTarget(testConfigId, sectionId = 0) {
            this.admin.questionForm.test_config_id = Number(testConfigId) || 0;
            this.admin.questionForm.section_id = Number(sectionId) || 0;
        },
        resetQuestionForm() {
            const keepTestId = Number(this.admin.questionForm.test_config_id) || 0;
            const keepSectionId =
                Number(this.admin.questionForm.section_id) ||
                Number(this.activeAdminTestSections[0]?.id) ||
                0;
            this.admin.questionForm = {
                id: 0,
                test_config_id: keepTestId,
                section_id: keepSectionId,
                question_text: "",
                question_type: "one_answer",
                points: 1,
                options: ["", "", "", ""],
                correct_indices: [],
                accepted_answers_text: "",
            };
        },
        openAddQuestionModal(config, section = null) {
            this.admin.questionModalMode = "create";
            this.setQuestionTarget(config?.id, section?.id || this.activeAdminTestSections[0]?.id || 0);
            this.resetQuestionForm();
            this.admin.questionModalOpen = true;
        },
        openEditQuestionModal(question) {
            const options = Array.isArray(question?.options) ? question.options.map((item) => String(item)) : ["", ""];
            const questionType = question?.question_type || "one_answer";
            const acceptedAnswers = Array.isArray(question?.accepted_answers) ? question.accepted_answers : [];
            this.admin.questionModalMode = "edit";
            this.admin.questionForm = {
                id: Number(question?.id) || 0,
                test_config_id: Number(question?.test_config_id) || Number(this.activeAdminTestConfig?.id) || 0,
                section_id: Number(question?.section_id) || Number(this.activeAdminTestSections[0]?.id) || 0,
                question_text: String(question?.question_text || ""),
                question_type: questionType,
                points: Math.max(Number(question?.points) || 1, 1),
                options: questionType === "true_false" ? ["True", "False"] : options.length >= 2 ? options : ["", ""],
                correct_indices: this.getQuestionCorrectIndices(question),
                accepted_answers_text: acceptedAnswers.join("\n"),
            };
            this.admin.questionModalOpen = true;
        },
        closeQuestionModal() {
            this.admin.questionModalOpen = false;
        },
        isCorrectOption(index) {
            return this.admin.questionForm.correct_indices.includes(index);
        },
        toggleCorrectOption(index, checked) {
            if (!this.questionAllowsMultipleCorrect()) {
                this.admin.questionForm.correct_indices = checked ? [index] : [];
                return;
            }
            const current = new Set(this.admin.questionForm.correct_indices);
            if (checked) {
                current.add(index);
            } else {
                current.delete(index);
            }
            this.admin.questionForm.correct_indices = Array.from(current).sort((a, b) => a - b);
        },
        addQuestionOption() {
            if (!this.questionUsesOptions() || this.questionOptionsLocked()) return;
            if (this.admin.questionForm.options.length >= 10) return;
            this.admin.questionForm.options.push("");
        },
        removeQuestionOption(index) {
            if (!this.questionUsesOptions() || this.questionOptionsLocked()) return;
            if (this.admin.questionForm.options.length <= 2) return;
            this.admin.questionForm.options.splice(index, 1);
            this.admin.questionForm.correct_indices = this.admin.questionForm.correct_indices
                .filter((item) => item !== index)
                .map((item) => (item > index ? item - 1 : item))
                .sort((a, b) => a - b);
        },
        handleQuestionTypeChange() {
            const form = this.admin.questionForm;
            if (form.question_type === "true_false") {
                form.options = ["True", "False"];
                form.correct_indices = form.correct_indices.filter((item) => item === 0 || item === 1).slice(0, 1);
                if (!form.correct_indices.length) form.correct_indices = [0];
                form.accepted_answers_text = "";
                return;
            }
            if (form.question_type === "open_question") {
                form.options = [];
                form.correct_indices = [];
                return;
            }
            if (!Array.isArray(form.options) || form.options.length < 2) {
                form.options = ["", "", "", ""];
            } else if (form.options.length === 2 && form.options[0] === "True" && form.options[1] === "False") {
                form.options = ["", "", "", ""];
            }
            form.accepted_answers_text = "";
            if (form.question_type === "one_answer" && form.correct_indices.length > 1) {
                form.correct_indices = [form.correct_indices[0]];
            }
        },
        validateQuestionForm() {
            const form = this.admin.questionForm;
            const questionType = form.question_type || "one_answer";
            const points = Number(form.points);
            if (!form.test_config_id) {
                this.error = "Select a test before saving a question.";
                return null;
            }
            if (!form.section_id) {
                this.error = "Select a section before saving a question.";
                return null;
            }
            if (!form.question_text.trim()) {
                this.error = "Question text is required.";
                return null;
            }
            if (!Number.isInteger(points) || points < 1 || points > 100) {
                this.error = "Score must be a whole number from 1 to 100.";
                return null;
            }
            if (questionType === "open_question") {
                const acceptedAnswers = String(form.accepted_answers_text || "")
                    .split(/\r?\n/)
                    .map((item) => item.trim())
                    .filter(Boolean);
                if (!acceptedAnswers.length) {
                    this.error = "Open questions need at least one accepted answer.";
                    return null;
                }
                return {
                    test_config_id: Number(form.test_config_id),
                    section_id: Number(form.section_id),
                    question_text: form.question_text,
                    question_type: questionType,
                    points,
                    options: [],
                    correct_indices: [],
                    accepted_answers: acceptedAnswers,
                };
            }

            const cleanedOptions = questionType === "true_false"
                ? ["True", "False"]
                : form.options.map((item) => String(item).trim());
            if (cleanedOptions.length < 2) {
                this.error = "At least 2 options are required.";
                return null;
            }
            if (cleanedOptions.some((item) => !item)) {
                this.error = "All options are required.";
                return null;
            }
            const uniqueOptionsCount = new Set(cleanedOptions.map((item) => item.toLowerCase())).size;
            if (uniqueOptionsCount !== cleanedOptions.length) {
                this.error = "Question options must be unique.";
                return null;
            }
            const selectedCorrect = Array.from(new Set(form.correct_indices))
                .filter((item) => Number.isInteger(item) && item >= 0 && item < cleanedOptions.length)
                .sort((a, b) => a - b);
            if (!selectedCorrect.length) {
                this.error = "Select at least one correct answer.";
                return null;
            }
            if ((questionType === "one_answer" || questionType === "true_false") && selectedCorrect.length !== 1) {
                this.error = "This question type needs exactly one correct answer.";
                return null;
            }
            if (questionType === "multiple_choice" && selectedCorrect.length < 2) {
                this.error = "Multiple choice needs at least two correct answers.";
                return null;
            }
            return {
                test_config_id: Number(form.test_config_id),
                section_id: Number(form.section_id),
                question_text: form.question_text,
                question_type: questionType,
                points,
                options: cleanedOptions,
                correct_indices: selectedCorrect,
                accepted_answers: [],
            };
        },
        async saveAdminSection() {
            this.clearNotices();
            const form = this.admin.sectionForm;
            const testId = Number(form.test_config_id) || Number(this.activeAdminTestConfig?.id) || 0;
            const payload = {
                title: String(form.title || "").trim(),
                questions_per_attempt: Number(form.questions_per_attempt) || 0,
                shuffle_questions: Boolean(form.shuffle_questions),
                position: Number(form.position) || 1,
            };
            if (!testId) {
                this.error = "Select a test before adding a section.";
                return;
            }
            if (!payload.title) {
                this.error = "Section title is required.";
                return;
            }
            this.busy = true;
            try {
                if (this.admin.sectionModalMode === "edit" && form.id) {
                    await this.request("PATCH", `/webapi/admin/test-sections/${form.id}`, payload);
                    this.success = "Section updated.";
                } else {
                    await this.request("POST", `/webapi/admin/test-configs/${testId}/sections`, payload);
                    this.success = "Section added.";
                }
                await this.loadAdmin();
                this.closeSectionModal();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async deleteAdminSection() {
            const sectionId = Number(this.admin.sectionForm.id) || 0;
            if (!sectionId) return;
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("DELETE", `/webapi/admin/test-sections/${sectionId}`);
                this.success = "Section deleted.";
                this.closeSectionModal();
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async submitBatchQuestionUpdate() {
            this.clearNotices();
            const questionIds = this.admin.selectedQuestionIds.map((item) => Number(item)).filter(Boolean);
            if (!questionIds.length) return;
            const payload = { question_ids: questionIds };
            const targetSection = Number(this.admin.batchForm.section_id) || 0;
            const pointsText = String(this.admin.batchForm.points ?? "").trim();
            if (targetSection) payload.section_id = targetSection;
            if (pointsText) {
                const points = Number(pointsText);
                if (!Number.isInteger(points) || points < 1 || points > 100) {
                    this.error = "Batch score must be a whole number from 1 to 100.";
                    return;
                }
                payload.points = points;
            }
            if (!payload.section_id && !payload.points) {
                this.error = "Choose at least one batch change.";
                return;
            }
            this.busy = true;
            try {
                await this.request("PATCH", "/webapi/admin/questions/batch", payload);
                this.success = "Selected questions updated.";
                this.closeBatchModal();
                this.clearSelectedQuestions();
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async deleteSelectedQuestions() {
            const questionIds = this.admin.selectedQuestionIds.map((item) => Number(item)).filter(Boolean);
            if (!questionIds.length) return;
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("POST", "/webapi/admin/questions/batch-delete", { question_ids: questionIds });
                this.success = "Selected questions deleted.";
                this.clearSelectedQuestions();
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async submitAdminQuestion() {
            this.clearNotices();
            const payload = this.validateQuestionForm();
            if (!payload) return;
            this.busy = true;
            try {
                if (this.admin.questionModalMode === "edit" && this.admin.questionForm.id) {
                    await this.request("PATCH", `/webapi/admin/questions/${this.admin.questionForm.id}`, {
                        section_id: payload.section_id,
                        question_text: payload.question_text,
                        question_type: payload.question_type,
                        points: payload.points,
                        options: payload.options,
                        correct_indices: payload.correct_indices,
                        accepted_answers: payload.accepted_answers,
                    });
                    this.success = "Question updated.";
                } else {
                    await this.request("POST", "/webapi/admin/questions", payload);
                    this.success = "Question added.";
                }
                await this.loadAdmin();
                this.closeQuestionModal();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async deleteAdminQuestion() {
            if (!this.admin.questionForm.id) return;
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("DELETE", `/webapi/admin/questions/${this.admin.questionForm.id}`);
                this.success = "Question deleted.";
                this.toggleQuestionSelection(this.admin.questionForm.id, false);
                await this.loadAdmin();
                this.closeQuestionModal();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async deleteAdminTest() {
            const target = this.activeAdminTestConfig;
            if (!target) return;
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("DELETE", `/webapi/admin/test-configs/${target.id}`);
                this.success = "Test deleted.";
                await this.loadAdmin();
                this.admin.testFormMode = "create";
                this.resetAdminTestForm();
                this.admin.testModalOpen = false;
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async deleteAdminUser() {
            const target = this.activeAdminUser;
            if (!target) return;
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("DELETE", `/webapi/admin/users/${target.id}`);
                this.admin.selectedUserStats = null;
                this.admin.selectedUserAttemptId = 0;
                this.closeUserModal();
                await this.loadAdmin();
                if (this.activeAdminUser) {
                    await this.selectAdminUser(this.activeAdminUser.id);
                }
                this.success = "User deleted.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async saveAdminTest() {
            this.clearNotices();
            const form = this.admin.testForm;
            if (!form.topic_name.trim() || !form.level_name.trim()) {
                this.error = "Topic and level are required.";
                return;
            }
            const penaltyLimit = Number(form.max_cheat_violations) || 3;
            if (!Number.isInteger(penaltyLimit) || penaltyLimit < 1 || penaltyLimit > 20) {
                this.error = "Penalty violations must be a whole number from 1 to 20.";
                return;
            }
            this.busy = true;
            try {
                const payload = {
                    topic_name: form.topic_name,
                    level_name: form.level_name,
                    duration_minutes: Number(form.duration_minutes),
                    passing_percent: Number(form.passing_percent),
                    questions_per_attempt: Number(form.questions_per_attempt) || 0,
                    shuffle_options: Boolean(form.shuffle_options),
                    max_cheat_violations: penaltyLimit,
                    is_active: Boolean(form.is_active),
                    status: form.status || "draft",
                    review_show_section_breakdown: Boolean(form.review_show_section_breakdown),
                    review_show_wrong_answers: Boolean(form.review_show_wrong_answers),
                    review_show_correct_answers: Boolean(form.review_show_correct_answers),
                    review_show_open_answers: Boolean(form.review_show_open_answers),
                    review_show_time_spent: Boolean(form.review_show_time_spent),
                    certificate_enabled: Boolean(form.certificate_enabled),
                    badge_enabled: Boolean(form.badge_enabled),
                    badge_threshold_percent: Number(form.badge_threshold_percent) || 90,
                    badge_asset: String(form.badge_asset || "").trim() || null,
                    assessment_visibility: form.assessment_visibility || "public",
                };
                if (this.admin.testFormMode === "update" && form.id) {
                    await this.request("PATCH", `/webapi/admin/test-configs/${form.id}`, payload);
                    this.success = "Test updated.";
                    await this.loadAdmin();
                    const fresh = this.admin.test_configs.find((item) => item.id === form.id);
                    if (fresh) this.prepareEditTest(fresh);
                } else {
                    const created = await this.request("POST", "/webapi/admin/test-configs", payload);
                    this.success = "Test created.";
                    await this.loadAdmin();
                    const createdId = Number(created?.id || 0);
                    const fresh =
                        this.admin.test_configs.find((item) => item.id === createdId) ||
                        this.admin.test_configs.find(
                            (item) =>
                                String(item.topic_name).trim().toLowerCase() === form.topic_name.trim().toLowerCase() &&
                                String(item.level_name).trim().toLowerCase() === form.level_name.trim().toLowerCase(),
                        );
                    if (fresh) {
                        this.prepareEditTest(fresh);
                        const firstSection = (this.admin.sections || []).find((item) => Number(item.test_config_id) === Number(fresh.id));
                        this.setQuestionTarget(fresh.id, firstSection?.id || 0);
                    } else {
                        this.admin.testFormMode = "create";
                        this.resetAdminTestForm();
                    }
                }
                this.closeTestModal();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async publishAdminTest() {
            const target = this.activeAdminTestConfig;
            if (!target) return;
            this.clearNotices();
            this.busy = true;
            try {
                if (this.canPublishAssessment(target)) {
                    await this.request("POST", `/webapi/admin/test-configs/${target.id}/publish`);
                    this.success = "Test published.";
                } else {
                    await this.request("POST", `/webapi/admin/test-configs/${target.id}/submit-approval`);
                    this.success = "Test submitted for approval.";
                }
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        parseIdList(value) {
            return String(value || "")
                .split(/[,\s]+/)
                .map((item) => Number(item))
                .filter((item) => Number.isInteger(item) && item > 0);
        },
        async loadQuestionAnalytics() {
            this.clearNotices();
            const targetId = Number(this.admin.analyticsTestConfigId) || Number(this.activeAdminTestConfig?.id) || 0;
            this.busy = true;
            try {
                const suffix = targetId ? `?test_config_id=${targetId}` : "";
                this.admin.analytics = await this.request("GET", `/webapi/admin/question-analytics${suffix}`);
                this.admin.analyticsTestConfigId = targetId;
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async toggleAdminTestOfficial(official = true) {
            const target = this.activeAdminTestConfig;
            if (!target?.id) return;
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("POST", `/webapi/admin/test-configs/${target.id}/official`, { official: Boolean(official) });
                this.success = official ? "Assessment marked official." : "Official label removed.";
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async setCourseBuilderTab(tab) {
            const allowed = new Set(["overview", "content", "preview", "access", "learners", "insights"]);
            this.admin.courseBuilderTab = allowed.has(tab) ? tab : "overview";
            this.scheduleAdminSortableRefresh();
            await this.refreshActiveCourseBuilderTabData();
        },
        async refreshActiveCourseBuilderTabData() {
            if (this.admin.courseBuilderTab === "access") {
                await Promise.all([this.refreshCourseReadiness(), this.refreshCourseAccess()]);
            } else if (this.admin.courseBuilderTab === "learners") {
                await this.refreshCourseLearners();
            } else if (this.admin.courseBuilderTab === "insights") {
                await Promise.all([this.refreshCourseAnalytics(), this.refreshCourseActivity()]);
            }
        },
        prepareCourseLaunchForm(course = this.activeAdminCourse) {
            const assignment = (this.admin.learning_assignments || []).find((item) => {
                return item.target_type === "course" && Number(item.course_id) === Number(course?.id);
            });
            this.admin.courseLaunchForm = {
                access_mode: String(course?.visibility || "private"),
                title: assignment?.title || (course?.title ? `Course: ${course.title}` : ""),
                deadline_at: assignment?.deadline_at ? String(assignment.deadline_at).slice(0, 16) : "",
                user_ids: this.normalizedIdList(assignment?.user_ids || []),
                group_ids: this.normalizedIdList(assignment?.group_ids || []),
            };
            this.admin.courseLaunchUserSearch = "";
            this.admin.courseLaunchGroupSearch = "";
        },
        async refreshCourseReadiness() {
            const course = this.activeAdminCourse;
            if (!course?.id) {
                this.admin.courseReadiness = null;
                return;
            }
            try {
                this.admin.courseReadiness = await this.request("GET", `/webapi/admin/courses/${course.id}/readiness`);
            } catch (error) {
                this.error = error.message;
            }
        },
        async refreshCourseAccess() {
            const course = this.activeAdminCourse;
            if (!course?.id) {
                this.admin.access.courseGrants = [];
                return;
            }
            try {
                this.admin.access.courseGrants = await this.request("GET", `/webapi/access/grants?scope_type=course&scope_id=${course.id}`);
            } catch (error) {
                this.admin.access.courseGrants = [];
            }
        },
        async refreshTestAccess() {
            const target = this.activeAdminTestConfig;
            if (!target?.id) {
                this.admin.access.testGrants = [];
                return;
            }
            try {
                this.admin.access.testGrants = await this.request("GET", `/webapi/access/grants?scope_type=assessment&scope_id=${target.id}`);
            } catch (error) {
                this.admin.access.testGrants = [];
            }
        },
        async refreshAccessUsers() {
            const target = this.activeAccessTarget;
            if (!target?.id) {
                this.admin.access.users = [];
                return;
            }
            const scopeType = this.admin.access.mode === "course" ? "course" : "assessment";
            try {
                this.admin.access.users = await this.request("GET", `/webapi/access/users?scope_type=${scopeType}&scope_id=${target.id}`);
            } catch (_error) {
                this.admin.access.users = (this.admin.users || []).filter((user) => Number(user.id) !== Number(this.me?.id));
            }
        },
        async openAccessModal(mode = null) {
            const nextMode = mode || (this.admin.activeTab === "courses" ? "course" : "assessment");
            const target = nextMode === "course" ? this.activeAdminCourse : this.activeAdminTestConfig;
            if (!target?.id) {
                this.error = nextMode === "course" ? "Select a course first." : "Select an assessment first.";
                return;
            }
            this.clearNotices();
            this.admin.access.mode = nextMode;
            this.admin.access.modalOpen = true;
            if (nextMode === "course") {
                await Promise.all([this.refreshCourseAccess(), this.refreshAccessUsers()]);
            } else {
                await Promise.all([this.refreshTestAccess(), this.refreshAccessUsers()]);
            }
        },
        closeAccessModal() {
            this.admin.access.modalOpen = false;
        },
        async grantActiveAccess() {
            if (this.admin.access.mode === "course") {
                await this.grantCourseAccess();
            } else {
                await this.grantTestAccess();
            }
        },
        async grantCourseAccess() {
            const course = this.activeAdminCourse;
            const userId = Number(this.admin.access.courseGrantForm.user_id) || 0;
            const permission = String(this.admin.access.courseGrantForm.permission || "").trim();
            if (!course?.id || !permission) return;
            if (!userId) {
                this.error = "Choose a user.";
                return;
            }
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("POST", "/webapi/access/grants", {
                    user_id: userId,
                    permission,
                    scope_type: "course",
                    scope_id: course.id,
                });
                this.admin.access.courseGrantForm.user_id = "";
                await this.refreshCourseAccess();
                this.success = "Access granted.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async grantTestAccess() {
            const target = this.activeAdminTestConfig;
            const userId = Number(this.admin.access.testGrantForm.user_id) || 0;
            const permission = String(this.admin.access.testGrantForm.permission || "").trim();
            if (!target?.id || !permission) return;
            if (!userId) {
                this.error = "Choose a user.";
                return;
            }
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("POST", "/webapi/access/grants", {
                    user_id: userId,
                    permission,
                    scope_type: "assessment",
                    scope_id: target.id,
                });
                this.admin.access.testGrantForm.user_id = "";
                await this.refreshTestAccess();
                this.success = "Access granted.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async revokeAccessGrant(grant, type = "course") {
            if (!grant?.id) return;
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("DELETE", `/webapi/access/grants/${grant.id}`);
                if (type === "assessment") await this.refreshTestAccess();
                else await this.refreshCourseAccess();
                this.success = "Access revoked.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async refreshCourseLearners() {
            const course = this.activeAdminCourse;
            if (!course?.id) {
                this.admin.courseLearners = [];
                return;
            }
            try {
                this.admin.courseLearners = await this.request("GET", `/webapi/admin/courses/${course.id}/learners`);
            } catch (error) {
                this.error = error.message;
            }
        },
        async refreshCourseAnalytics() {
            const course = this.activeAdminCourse;
            if (!course?.id) {
                this.admin.courseAnalytics = null;
                return;
            }
            try {
                this.admin.courseAnalytics = await this.request("GET", `/webapi/admin/courses/${course.id}/analytics`);
            } catch (error) {
                this.error = error.message;
            }
        },
        async refreshCourseActivity() {
            const course = this.activeAdminCourse;
            if (!course?.id) {
                this.admin.courseActivity = [];
                return;
            }
            try {
                this.admin.courseActivity = await this.request("GET", `/webapi/admin/courses/${course.id}/activity`);
            } catch (error) {
                this.error = error.message;
            }
        },
        async launchCourse(accessMode) {
            const course = this.activeAdminCourse;
            if (!course?.id) return;
            const form = this.admin.courseLaunchForm;
            const payload = {
                access_mode: accessMode || form.access_mode || "private",
                title: String(form.title || `Course: ${course.title}`).trim(),
                deadline_at: form.deadline_at ? new Date(form.deadline_at).toISOString() : null,
                user_ids: this.normalizedIdList(form.user_ids),
                group_ids: this.normalizedIdList(form.group_ids),
            };
            if (payload.access_mode === "assignment_only" && !payload.user_ids.length && !payload.group_ids.length) {
                this.error = "Choose learners or groups before assigning the course.";
                return;
            }
            this.clearNotices();
            this.busy = true;
            try {
                if (payload.access_mode === "public" && !this.canPublishCourse(course)) {
                    await this.request("POST", `/webapi/admin/courses/${course.id}/submit-approval`);
                    this.success = "Course submitted for approval.";
                    await this.loadAdmin();
                    await this.refreshCourseReadiness();
                    return;
                }
                const saved = await this.request("POST", `/webapi/admin/courses/${course.id}/launch`, payload);
                this.success = payload.access_mode === "public" ? "Course is public." : (payload.access_mode === "assignment_only" ? "Course assigned." : "Course kept private.");
                await this.loadAdmin();
                this.admin.selectedCourseId = Number(saved.id) || Number(course.id);
                this.prepareCourseForm(this.activeAdminCourse || saved);
                this.prepareCourseLaunchForm(this.activeAdminCourse || saved);
                await this.refreshCourseReadiness();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async archiveCourse() {
            const course = this.activeAdminCourse;
            if (!course?.id) return;
            this.clearNotices();
            this.busy = true;
            try {
                const payload = {
                    title: course.title,
                    subtitle: course.subtitle || "",
                    summary: course.summary || "",
                    level: course.level || "",
                    language: course.language || "English",
                    instructor_name: course.instructor_name || "",
                    estimated_minutes: Number(course.estimated_minutes) || 0,
                    skills: course.skills || [],
                    learning_objectives: course.learning_objectives || [],
                    visibility: "private",
                    status: "archived",
                    cover_url: course.cover_url || null,
                    xp_reward: Number(course.xp_reward) || 0,
                    completion_badge_enabled: Boolean(course.completion_badge_enabled),
                    certificate_enabled: Boolean(course.certificate_enabled),
                    badge_enabled: Boolean(course.badge_enabled),
                    strict_media: Boolean(course.strict_media),
                    max_media_violations: Number(course.max_media_violations) || 0,
                };
                await this.request("PATCH", `/webapi/admin/courses/${course.id}`, payload);
                this.success = "Course archived.";
                await this.loadAdmin();
                this.prepareCourseForm(this.activeAdminCourse);
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async requestCourseAuthoringSuggestions() {
            const form = this.admin.courseAuthoringForm;
            const payload = {
                title: String(form.title || this.admin.courseForm.title || this.activeAdminCourse?.title || "").trim(),
                audience: String(form.audience || "").trim(),
                goal: String(form.goal || "").trim(),
                level: String(form.level || this.admin.courseForm.level || "").trim(),
                duration_minutes: Number(form.duration_minutes) || Number(this.admin.courseForm.estimated_minutes) || 120,
                skills: this.parseTextLines(form.skills_text || this.admin.courseForm.skills_text),
            };
            if (!payload.title) {
                this.error = "Add a course title before asking for an outline.";
                return;
            }
            this.clearNotices();
            this.busy = true;
            try {
                this.admin.courseAuthoringSuggestion = await this.request("POST", "/webapi/admin/courses/authoring-suggestions", payload);
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        applyCourseSuggestion() {
            const suggestion = this.admin.courseAuthoringSuggestion;
            if (!suggestion?.course) return;
            const course = suggestion.course;
            this.admin.courseForm = {
                ...this.admin.courseForm,
                title: course.title || this.admin.courseForm.title,
                subtitle: course.subtitle || this.admin.courseForm.subtitle,
                summary: course.summary || this.admin.courseForm.summary,
                level: course.level || this.admin.courseForm.level,
                estimated_minutes: Number(course.estimated_minutes) || Number(this.admin.courseForm.estimated_minutes) || 0,
                skills_text: this.linesFromList(course.skills || this.parseTextLines(this.admin.courseForm.skills_text)),
                learning_objectives_text: this.linesFromList(course.learning_objectives || this.parseTextLines(this.admin.courseForm.learning_objectives_text)),
            };
            this.success = "Suggestion copied into the course overview. Save the course when ready.";
        },
        exportCourseLearners() {
            const course = this.activeAdminCourse;
            if (!course?.id) return;
            window.location.href = `/webapi/admin/courses/${course.id}/export`;
        },
        selectAdminCourse(courseId) {
            this.admin.selectedCourseId = Number(courseId) || 0;
            this.admin.coursePreviewBlockId = 0;
            this.admin.courseModalOpen = false;
            this.admin.courseOverviewModalOpen = false;
            this.admin.courseAuthoringModalOpen = false;
            this.admin.courseChapterCreateModalOpen = false;
            this.admin.courseChapterModalOpen = false;
            this.admin.courseSectionCreateModalOpen = false;
            this.admin.courseSectionModalOpen = false;
            this.admin.courseBlockModalOpen = false;
            this.prepareCourseForm(this.activeAdminCourse || null);
            this.prepareCourseLaunchForm(this.activeAdminCourse || null);
            if (this.admin.courseBuilderTab === "access") this.refreshCourseReadiness();
            if (this.admin.courseBuilderTab === "learners") this.refreshCourseLearners();
            if (this.admin.courseBuilderTab === "insights") {
                this.refreshCourseAnalytics();
                this.refreshCourseActivity();
            }
        },
        openCreateCourseMode() {
            this.openCreateCourseModal();
        },
        openCreateCourseModal() {
            this.admin.selectedCourseId = 0;
            this.admin.coursePreviewBlockId = 0;
            this.prepareCourseForm(null);
            this.admin.courseOverviewModalOpen = false;
            this.admin.courseAuthoringModalOpen = false;
            this.admin.courseModalOpen = true;
        },
        openEditCourseModal(course = this.activeAdminCourse) {
            if (!course?.id) return;
            this.admin.selectedCourseId = Number(course.id) || this.admin.selectedCourseId;
            this.prepareCourseForm(course);
            this.admin.courseOverviewModalOpen = false;
            this.admin.courseAuthoringModalOpen = false;
            this.admin.courseModalOpen = true;
        },
        openCourseOverviewModal() {
            if (!this.activeAdminCourse?.id) return;
            this.admin.courseModalOpen = false;
            this.admin.courseAuthoringModalOpen = false;
            this.admin.courseOverviewModalOpen = true;
        },
        closeCourseOverviewModal() {
            this.admin.courseOverviewModalOpen = false;
        },
        openCourseAuthoringModal() {
            if (!this.activeAdminCourse?.id) return;
            this.prepareCourseForm(this.activeAdminCourse);
            this.admin.courseModalOpen = false;
            this.admin.courseOverviewModalOpen = false;
            this.admin.courseAuthoringModalOpen = true;
        },
        closeCourseAuthoringModal() {
            this.admin.courseAuthoringModalOpen = false;
        },
        closeCourseModal() {
            this.admin.courseModalOpen = false;
            if (!this.activeAdminCourse && this.admin.courses.length) {
                this.admin.selectedCourseId = Number(this.admin.courses[0].id) || 0;
            }
            if (this.activeAdminCourse) this.prepareCourseForm(this.activeAdminCourse);
            else this.clearCourseEditor();
        },
        clearCourseEditor() {
            this.admin.courseModalOpen = false;
            this.admin.courseOverviewModalOpen = false;
            this.admin.courseAuthoringModalOpen = false;
            this.admin.courseChapterCreateModalOpen = false;
            this.admin.courseChapterModalOpen = false;
            this.admin.courseSectionCreateModalOpen = false;
            this.admin.courseSectionModalOpen = false;
            this.admin.courseBlockModalOpen = false;
            this.admin.coursePreviewBlockId = 0;
            this.admin.courseFormMode = "idle";
            this.admin.courseForm = {
                id: 0,
                title: "",
                subtitle: "",
                summary: "",
                level: "",
                language: "English",
                instructor_name: "",
                estimated_minutes: 0,
                skills_text: "",
                learning_objectives_text: "",
                visibility: "private",
                status: "draft",
                cover_url: "",
                xp_reward: 100,
                completion_badge_enabled: true,
                certificate_enabled: false,
                badge_enabled: true,
                strict_media: false,
                max_media_violations: 3,
            };
            this.admin.chapterForm = { title: "", description: "", estimated_minutes: 0, learning_objectives_text: "", position: "" };
            this.admin.courseSectionForm = { chapter_id: 0, title: "", description: "", estimated_minutes: 0, position: "" };
            this.resetCourseBlockForm();
        },
        prepareCourseForm(course = null) {
            this.admin.courseFormMode = course ? "update" : "create";
            this.admin.courseForm = {
                id: Number(course?.id) || 0,
                title: String(course?.title || ""),
                subtitle: String(course?.subtitle || ""),
                summary: String(course?.summary || ""),
                level: String(course?.level || ""),
                language: String(course?.language || "English"),
                instructor_name: String(course?.instructor_name || ""),
                estimated_minutes: Number(course?.estimated_minutes) || 0,
                skills_text: this.linesFromList(course?.skills || []),
                learning_objectives_text: this.linesFromList(course?.learning_objectives || []),
                visibility: String(course?.visibility || "private"),
                status: String(course?.status || "draft"),
                cover_url: String(course?.cover_url || ""),
                xp_reward: Number(course?.xp_reward) || 100,
                completion_badge_enabled: course ? Boolean(course.completion_badge_enabled) : true,
                certificate_enabled: course ? Boolean(course.certificate_enabled) : false,
                badge_enabled: course ? Boolean(course.badge_enabled) : true,
                strict_media: course ? Boolean(course.strict_media) : false,
                max_media_violations: Number(course?.max_media_violations ?? 3),
            };
            this.resetCourseBlockForm();
        },
        resetCourseBlockForm() {
            this.admin.courseBlockForm = {
                id: 0,
                section_id: this.activeAdminCourseFirstSectionId,
                title: "",
                description: "",
                block_type: "rich_text",
                required: true,
                content_html: "",
                project_instructions: "",
                discussion_prompt: "",
                estimated_minutes: 0,
                alt_text: "",
                transcript: "",
                source_label: "",
                rubric_text: "",
                completion_rule: "manual",
                external_url: "",
                asset_id: 0,
                asset_label: "",
                test_config_id: 0,
                gate_type: "none",
                completion_threshold_percent: 95,
                strict_media: Boolean(this.activeAdminCourse?.strict_media),
                max_media_violations: 3,
                xp_reward: 10,
            };
            this.admin.courseBlockDraftOpen = false;
            this.admin.courseBlockModalOpen = false;
        },
        courseBlockKindLabel(blockOrType) {
            const type = typeof blockOrType === "string" ? blockOrType : blockOrType?.block_type;
            const labels = {
                rich_text: "Lesson",
                image: "Image",
                video: "Video",
                file: "File",
                link: "Link",
                assessment: "Assessment",
                project: "Project",
                discussion: "Discussion",
                external_tool: "External Tool",
            };
            return labels[type] || "Content";
        },
        courseVisibilityLabel(value) {
            const labels = {
                private: "Private",
                assignment_only: "Assignment only",
                public: "Public",
            };
            return labels[value] || "Private";
        },
        courseLearnerSummary() {
            const learners = Array.isArray(this.admin.courseLearners) ? this.admin.courseLearners : [];
            const total = learners.length;
            const completed = learners.filter((learner) => String(learner.status || "") === "completed").length;
            const overdue = learners.filter((learner) => Boolean(learner.overdue)).length;
            const averageProgress = total
                ? Math.round(learners.reduce((sum, learner) => sum + (Number(learner.percent_complete) || 0), 0) / total)
                : 0;
            return { total, completed, overdue, averageProgress };
        },
        courseLearnerStatusLabel(learner) {
            if (learner?.overdue) return "Overdue";
            const labels = {
                not_started: "Not Started",
                in_progress: "In Progress",
                completed: "Completed",
                failed: "Failed",
                locked: "Locked",
                abandoned: "Abandoned",
            };
            return labels[String(learner?.status || "")] || "Not Started";
        },
        courseLearnerStatusClass(learner) {
            if (learner?.overdue) return "overdue";
            return String(learner?.status || "not_started").replace(/_/g, "-");
        },
        courseLearnerSourceLabel(value) {
            const source = String(value || "").trim();
            if (!source) return "Direct";
            const labels = {
                self: "Self",
                assignment: "Assignment",
                admin: "Admin",
                group: "Group",
            };
            return labels[source] || source.replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
        },
        courseLearnerActivityLabel(learner) {
            const date = learner?.completed_at || learner?.last_activity_at || learner?.started_at;
            return date ? this.formatDate(date) : "No activity yet";
        },
        courseBlockRequirementLabel(block) {
            return block?.required ? "Required" : "Optional";
        },
        courseBlockCompletionLabel(block) {
            const threshold = Number(block?.completion_threshold_percent) || 0;
            const ruleLabels = {
                manual: "Manual completion",
                view: "View item",
                watch_threshold: "Watch threshold",
                pass_assessment: "Pass assessment",
                submit: "Submit project",
                participate: "Participate",
                launch: "Launch tool",
            };
            if (block?.block_type === "assessment") {
                const gateLabels = {
                    pre_test: "Pre-test",
                    inline: "In section",
                    final: "Final",
                    after_completion: "After completion",
                };
                return `${gateLabels[block?.gate_type] || "Assessment"} | ${ruleLabels[block?.completion_rule] || "Pass assessment"}`;
            }
            if (block?.block_type === "video" && threshold > 0) return `${threshold}% watched`;
            return ruleLabels[block?.completion_rule] || (threshold > 0 ? `${threshold}% completion` : "Completion");
        },
        courseVideoCompletionLabel(block) {
            const info = this.courseVideoInfo(block);
            if (info.mode === "external") {
                return `${info.provider || "External video"} opens outside the platform`;
            }
            return this.courseBlockCompletionLabel(block);
        },
        async handleCourseVideoProgress(block, event) {
            if (!block?.id || block?.progress?.status === "completed") return;
            const video = event?.currentTarget;
            const duration = Number(video?.duration) || 0;
            const currentTime = Number(video?.currentTime) || 0;
            if (!duration || !Number.isFinite(duration) || !Number.isFinite(currentTime)) return;
            const progressPercent = Math.max(0, Math.min(100, (currentTime / duration) * 100));
            const blockId = Number(block.id);
            const existing = this.courseSession.media_watch?.[blockId] || {};
            this.courseSession.media_watch = {
                ...(this.courseSession.media_watch || {}),
                [blockId]: {
                    ...existing,
                    progress_percent: progressPercent,
                    media_position_seconds: Math.floor(currentTime),
                    media_duration_seconds: Math.floor(duration),
                },
            };
            const threshold = Math.max(Math.min(Number(block.completion_threshold_percent) || 95, 100), 1);
            if (progressPercent < threshold || existing.completing) return;
            this.courseSession.media_watch = {
                ...(this.courseSession.media_watch || {}),
                [blockId]: {
                    ...this.courseSession.media_watch[blockId],
                    completing: true,
                },
            };
            await this.completeCourseBlock(block, progressPercent, {
                media_position_seconds: Math.floor(currentTime),
                media_duration_seconds: Math.floor(duration),
            });
        },
        courseModuleStats(chapter) {
            const blocks = [];
            for (const section of chapter?.sections || []) {
                for (const block of section.blocks || []) blocks.push(block);
            }
            const byType = blocks.reduce((counts, block) => {
                const type = String(block.block_type || "content");
                counts[type] = (counts[type] || 0) + 1;
                return counts;
            }, {});
            return {
                items: blocks.length,
                required: blocks.filter((block) => block.required).length,
                graded: blocks.filter((block) => block.block_type === "assessment" || block.block_type === "project").length,
                estimated_minutes: blocks.reduce((total, block) => total + (Number(block.estimated_minutes) || 0), 0) || Number(chapter?.estimated_minutes) || 0,
                byType,
            };
        },
        courseReadinessCounts() {
            const items = this.admin.courseReadiness?.items || [];
            return {
                total: items.length,
                ready: items.filter((item) => item.ok).length,
                blocked: items.filter((item) => !item.ok).length,
            };
        },
        courseBlockMediaUrl(block) {
            return this.courseBlockSourceUrl(block);
        },
        courseAssessmentLabel(block) {
            const test = block?.test_config;
            if (!test) return "No assessment selected";
            return `${test.topic_name || "Assessment"} - ${test.level_name || "Level"}`;
        },
        isCoursePreviewBlock(block) {
            const preview = this.activeAdminCoursePreviewBlock;
            return Boolean(preview?.id && block?.id && Number(preview.id) === Number(block.id));
        },
        selectCoursePreviewBlock(block) {
            const blockId = Number(block?.id) || 0;
            if (!blockId) return;
            this.admin.coursePreviewBlockId = blockId;
        },
        setCoursePreviewCollapsed(collapsed = !this.admin.coursePreviewCollapsed) {
            this.admin.coursePreviewCollapsed = Boolean(collapsed);
            if (!this.admin.coursePreviewCollapsed && Number(this.admin.coursePreviewWidth) < 300) {
                this.admin.coursePreviewWidth = 390;
            }
        },
        clampCoursePreviewWidth(value) {
            const viewportLimit = typeof window === "undefined" ? 860 : Math.max(320, Math.min(860, Math.round(window.innerWidth * 0.58)));
            return Math.min(Math.max(Math.round(Number(value) || 390), 300), viewportLimit);
        },
        resetCoursePreviewWidth() {
            this.admin.coursePreviewWidth = 390;
        },
        startCoursePreviewResize(event) {
            if (this.admin.coursePreviewCollapsed) return;
            event?.preventDefault?.();
            const startX = Number(event?.clientX) || 0;
            const startWidth = this.clampCoursePreviewWidth(this.admin.coursePreviewWidth);
            const resize = (moveEvent) => {
                const delta = startX - (Number(moveEvent?.clientX) || startX);
                this.admin.coursePreviewWidth = this.clampCoursePreviewWidth(startWidth + delta);
            };
            const release = () => {
                this.admin.coursePreviewResizing = false;
                window.removeEventListener("pointermove", resize, true);
                window.removeEventListener("pointerup", release, true);
                window.removeEventListener("pointercancel", release, true);
                this._coursePreviewResizeCleanup = null;
            };
            if (this._coursePreviewResizeCleanup) this._coursePreviewResizeCleanup();
            this._coursePreviewResizeCleanup = release;
            this.admin.coursePreviewResizing = true;
            window.addEventListener("pointermove", resize, true);
            window.addEventListener("pointerup", release, true);
            window.addEventListener("pointercancel", release, true);
        },
        handleCoursePreviewResizeKey(event) {
            if (!event || this.admin.coursePreviewCollapsed) return;
            const key = event.key;
            if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(key)) return;
            event.preventDefault();
            if (key === "Home") {
                this.admin.coursePreviewWidth = 300;
            } else if (key === "End") {
                this.admin.coursePreviewWidth = this.clampCoursePreviewWidth(860);
            } else {
                const step = event.shiftKey ? 80 : 32;
                const direction = key === "ArrowLeft" ? 1 : -1;
                this.admin.coursePreviewWidth = this.clampCoursePreviewWidth((Number(this.admin.coursePreviewWidth) || 390) + direction * step);
            }
        },
        editCourseBlockField(block, field = "content") {
            if (!block?.id) return;
            this.editCourseBlock(block, field);
        },
        handleCoursePreviewEditKey(event, block, field = "content") {
            if (!event || !["Enter", " "].includes(event.key)) return;
            event.preventDefault();
            this.editCourseBlockField(block, field);
        },
        startCourseContentItem(section, blockType = "rich_text") {
            const sectionId = Number(section?.id) || this.activeAdminCourseFirstSectionId;
            this.resetCourseBlockForm();
            this.admin.courseBlockForm.section_id = sectionId;
            this.admin.courseBlockForm.block_type = blockType;
            this.admin.courseBlockForm.gate_type = blockType === "assessment" ? "inline" : "none";
            const completionRules = {
                video: "watch_threshold",
                assessment: "pass_assessment",
                project: "submit",
                discussion: "participate",
                external_tool: "launch",
            };
            this.admin.courseBlockForm.completion_rule = completionRules[blockType] || "manual";
            if (blockType === "assessment") this.admin.courseBlockForm.required = true;
            this.admin.courseBlockDraftOpen = true;
            this.admin.courseBlockModalOpen = true;
            this.$nextTick(() => this.refreshCourseContentEditor());
        },
        editCourseBlock(block, focusField = "") {
            if (!block) return;
            this.selectCoursePreviewBlock(block);
            this.admin.courseBlockDraftOpen = false;
            this.admin.courseBlockFocusField = focusField || "";
            this.admin.courseBlockForm = {
                id: Number(block?.id) || 0,
                section_id: Number(block?.section_id) || this.activeAdminCourseFirstSectionId,
                title: String(block?.title || ""),
                description: String(block?.description || ""),
                block_type: String(block?.block_type || "rich_text"),
                required: block ? Boolean(block.required) : true,
                content_html: String(block?.content?.html || ""),
                project_instructions: String(block?.content?.instructions || ""),
                discussion_prompt: String(block?.content?.prompt || ""),
                estimated_minutes: Number(block?.estimated_minutes) || 0,
                alt_text: String(block?.alt_text || ""),
                transcript: String(block?.transcript || ""),
                source_label: String(block?.source_label || ""),
                rubric_text: this.rubricToText(block?.rubric || {}),
                completion_rule: String(block?.completion_rule || "manual"),
                external_url: String(block?.external_url || ""),
                asset_id: Number(block?.asset?.id) || 0,
                asset_label: block?.asset?.filename || "",
                test_config_id: Number(block?.test_config?.id) || 0,
                gate_type: String(block?.gate_type || "none"),
                completion_threshold_percent: Number(block?.completion_threshold_percent) || 95,
                strict_media: Boolean(block?.strict_media),
                max_media_violations: Number(block?.max_media_violations ?? 3),
                xp_reward: Number(block?.xp_reward) || 10,
            };
            this.admin.courseBlockModalOpen = true;
            this.$nextTick(() => {
                this.refreshCourseContentEditor();
                this.focusCourseBlockModalField(focusField);
            });
        },
        closeCourseBlockModal() {
            this.resetCourseBlockForm();
        },
        focusCourseBlockModalField(field = "") {
            const normalized = String(field || "").trim();
            if (!normalized) return;
            if (["content", "notes", "instructions", "prompt"].includes(normalized)) {
                const editor = this.$refs.courseContentEditor;
                editor?.focus?.();
                return;
            }
            const safeField = typeof CSS !== "undefined" && CSS.escape
                ? CSS.escape(normalized)
                : normalized.replace(/["\\]/g, "\\$&");
            const selector = `[data-course-block-field="${safeField}"]`;
            const target = this.adminDomRoot().querySelector(selector);
            target?.focus?.();
            const inputType = String(target?.getAttribute?.("type") || "").toLowerCase();
            if (target && typeof target.select === "function" && ["INPUT", "TEXTAREA"].includes(target.tagName) && !["checkbox", "radio", "file"].includes(inputType)) {
                target.select();
            }
        },
        courseContentEditorField() {
            const type = this.admin.courseBlockForm.block_type;
            if (type === "project") return "project_instructions";
            if (type === "discussion") return "discussion_prompt";
            return "content_html";
        },
        courseContentEditorTitle() {
            const type = this.admin.courseBlockForm.block_type;
            if (type === "project") return "Project Instructions";
            if (type === "discussion") return "Discussion Prompt";
            if (type === "image") return "Image Notes";
            if (type === "video") return "Video Notes";
            if (type === "file") return "Resource Notes";
            if (type === "link") return "Link Notes";
            if (type === "external_tool") return "Tool Instructions";
            if (type === "assessment") return "Assessment Instructions";
            return "Lesson Body";
        },
        courseContentEditorPlaceholder() {
            const type = this.admin.courseBlockForm.block_type;
            if (type === "project") return "Describe the task, deliverable, and what a strong submission includes.";
            if (type === "discussion") return "Ask one focused question learners can respond to.";
            if (type === "image") return "Add formatted context, callouts, or inspection notes for this image.";
            if (type === "video") return "Add viewing notes, key timestamps, or takeaways for this video.";
            if (type === "file") return "Explain how learners should use this resource.";
            if (type === "link") return "Add context for why this link matters and what to look for.";
            if (type === "external_tool") return "Add launch instructions and completion expectations.";
            if (type === "assessment") return "Add prep notes or rules learners should read before starting.";
            return "Write the lesson here. Use the toolbar for headings, lists, quotes, and links.";
        },
        courseContentEditorValue() {
            const field = this.courseContentEditorField();
            return field ? String(this.admin.courseBlockForm[field] || "") : "";
        },
        normalizeCourseEditorHtml(html) {
            const wrapper = document.createElement("div");
            wrapper.innerHTML = String(html || "");
            wrapper.querySelectorAll("div").forEach((node) => {
                const paragraph = document.createElement("p");
                while (node.firstChild) paragraph.appendChild(node.firstChild);
                node.replaceWith(paragraph);
            });
            wrapper.querySelectorAll("*").forEach((node) => {
                [...node.attributes].forEach((attr) => {
                    if (["style", "class"].includes(attr.name) || attr.name.startsWith("on")) node.removeAttribute(attr.name);
                });
            });
            return wrapper.innerHTML.trim();
        },
        refreshCourseContentEditor() {
            const editor = this.$refs.courseContentEditor;
            if (!editor) return;
            document.execCommand("defaultParagraphSeparator", false, "p");
            editor.innerHTML = this.courseContentEditorValue();
        },
        syncCourseContentEditor(event = null) {
            const editor = event?.currentTarget || this.$refs.courseContentEditor;
            const field = this.courseContentEditorField();
            if (!editor || !field) return;
            this.admin.courseBlockForm[field] = this.normalizeCourseEditorHtml(editor.innerHTML);
        },
        handleCourseBlockTypeChange() {
            const completionRules = {
                video: "watch_threshold",
                assessment: "pass_assessment",
                project: "submit",
                discussion: "participate",
                external_tool: "launch",
            };
            this.admin.courseBlockForm.completion_rule = completionRules[this.admin.courseBlockForm.block_type] || "manual";
            this.admin.courseBlockForm.gate_type = this.admin.courseBlockForm.block_type === "assessment" ? "inline" : "none";
            this.$nextTick(() => this.refreshCourseContentEditor());
        },
        formatCourseContent(command, value = null) {
            const editor = this.$refs.courseContentEditor;
            if (!editor) return;
            editor.focus();
            document.execCommand("defaultParagraphSeparator", false, "p");
            document.execCommand(command, false, value);
            this.syncCourseContentEditor({ currentTarget: editor });
        },
        formatCourseBlock(tag) {
            this.formatCourseContent("formatBlock", tag);
        },
        insertCourseEditorLink() {
            const raw = window.prompt("Link URL");
            const url = String(raw || "").trim();
            if (!url) return;
            if (!/^https?:\/\//i.test(url)) {
                this.error = "Use an http or https link.";
                return;
            }
            this.formatCourseContent("createLink", url);
            const editor = this.$refs.courseContentEditor;
            if (!editor) return;
            editor.querySelectorAll("a").forEach((link) => {
                if (link.getAttribute("href") === url) {
                    link.setAttribute("target", "_blank");
                    link.setAttribute("rel", "noopener noreferrer");
                }
            });
            this.syncCourseContentEditor({ currentTarget: editor });
        },
        pasteCourseEditorText(event) {
            event.preventDefault();
            const text = event.clipboardData?.getData("text/plain") || "";
            document.execCommand("insertText", false, text);
            this.$nextTick(() => this.syncCourseContentEditor());
        },
        openCourseChapterCreateModal() {
            if (!this.activeAdminCourse?.id) return;
            this.admin.chapterForm = {
                title: "",
                description: "",
                estimated_minutes: 0,
                learning_objectives_text: "",
                position: this.activeAdminCourseChapters.length + 1,
            };
            this.admin.courseChapterCreateModalOpen = true;
        },
        closeCourseChapterCreateModal() {
            this.admin.courseChapterCreateModalOpen = false;
            this.admin.chapterForm = { title: "", description: "", estimated_minutes: 0, learning_objectives_text: "", position: "" };
        },
        openCourseChapterEditModal(chapter) {
            if (!chapter?.id) return;
            this.admin.courseChapterEditForm = {
                id: Number(chapter.id) || 0,
                title: String(chapter.title || ""),
                description: String(chapter.description || ""),
                estimated_minutes: Number(chapter.estimated_minutes) || 0,
                learning_objectives_text: this.linesFromList(chapter.learning_objectives || []),
                position: Number(chapter.position) || "",
            };
            this.admin.courseChapterModalOpen = true;
        },
        closeCourseChapterEditModal() {
            this.admin.courseChapterModalOpen = false;
            this.admin.courseChapterEditForm = { id: 0, title: "", description: "", estimated_minutes: 0, learning_objectives_text: "", position: "" };
        },
        openCourseSectionCreateModal(chapter) {
            if (!chapter?.id) return;
            this.admin.courseSectionForm = {
                chapter_id: Number(chapter.id) || 0,
                title: "",
                description: "",
                estimated_minutes: 0,
                position: (chapter.sections || []).length + 1,
            };
            this.admin.courseSectionCreateModalOpen = true;
        },
        closeCourseSectionCreateModal() {
            this.admin.courseSectionCreateModalOpen = false;
            this.admin.courseSectionForm = { chapter_id: 0, title: "", description: "", estimated_minutes: 0, position: "" };
        },
        openCourseSectionEditModal(section) {
            if (!section?.id) return;
            this.admin.courseSectionEditForm = {
                id: Number(section.id) || 0,
                title: String(section.title || ""),
                description: String(section.description || ""),
                estimated_minutes: Number(section.estimated_minutes) || 0,
                position: Number(section.position) || "",
            };
            this.admin.courseSectionModalOpen = true;
        },
        closeCourseSectionEditModal() {
            this.admin.courseSectionModalOpen = false;
            this.admin.courseSectionEditForm = { id: 0, title: "", description: "", estimated_minutes: 0, position: "" };
        },
        courseSectionContentCount(section) {
            return Array.isArray(section?.blocks) ? section.blocks.length : 0;
        },
        courseChapterContentCount(chapter) {
            return (chapter?.sections || []).reduce((total, section) => total + this.courseSectionContentCount(section), 0);
        },
        async saveCourse() {
            const form = this.admin.courseForm;
            const payload = {
                title: String(form.title || "").trim(),
                subtitle: String(form.subtitle || "").trim(),
                summary: String(form.summary || "").trim(),
                level: String(form.level || "").trim(),
                language: String(form.language || "English").trim() || "English",
                instructor_name: String(form.instructor_name || "").trim(),
                estimated_minutes: Number(form.estimated_minutes) || 0,
                skills: this.parseTextLines(form.skills_text),
                learning_objectives: this.parseTextLines(form.learning_objectives_text),
                visibility: form.visibility || "private",
                status: form.status || "draft",
                cover_url: String(form.cover_url || "").trim() || null,
                xp_reward: Number(form.xp_reward) || 0,
                completion_badge_enabled: Boolean(form.completion_badge_enabled),
                certificate_enabled: Boolean(form.certificate_enabled),
                badge_enabled: Boolean(form.badge_enabled),
                strict_media: Boolean(form.strict_media),
                max_media_violations: Number(form.max_media_violations) || 0,
            };
            if (!payload.title) {
                this.error = "Course title is required.";
                return;
            }
            this.clearNotices();
            this.busy = true;
            try {
                const saved = this.admin.courseFormMode === "update" && form.id
                    ? await this.request("PATCH", `/webapi/admin/courses/${form.id}`, payload)
                    : await this.request("POST", "/webapi/admin/courses", payload);
                this.success = this.admin.courseFormMode === "update" ? "Course updated." : "Course created.";
                await this.loadAdmin();
                this.admin.selectedCourseId = Number(saved.id) || this.admin.selectedCourseId;
                this.prepareCourseForm(this.activeAdminCourse || saved);
                this.prepareCourseLaunchForm(this.activeAdminCourse || saved);
                if (this.admin.courseBuilderTab === "access") await this.refreshCourseReadiness();
                this.admin.courseModalOpen = false;
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async publishCourse() {
            const course = this.activeAdminCourse;
            if (!course?.id) return;
            this.clearNotices();
            this.busy = true;
            try {
                if (this.canPublishCourse(course)) {
                    await this.request("POST", `/webapi/admin/courses/${course.id}/publish`);
                    this.success = "Course published.";
                } else {
                    await this.request("POST", `/webapi/admin/courses/${course.id}/submit-approval`);
                    this.success = "Course submitted for approval.";
                }
                await this.loadAdmin();
                this.prepareCourseForm(this.activeAdminCourse);
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async toggleCourseOfficial(official = true) {
            const course = this.activeAdminCourse;
            if (!course?.id) return;
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("POST", `/webapi/admin/courses/${course.id}/official`, { official: Boolean(official) });
                this.success = official ? "Course marked official." : "Official label removed.";
                await this.loadAdmin();
                this.prepareCourseForm(this.activeAdminCourse);
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async deleteCourse(course) {
            if (!course?.id) return;
            this.busy = true;
            try {
                await this.request("DELETE", `/webapi/admin/courses/${course.id}`);
                this.success = "Course deleted.";
                await this.loadAdmin();
                if (this.activeAdminCourse) this.prepareCourseForm(this.activeAdminCourse);
                else this.clearCourseEditor();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async saveCourseChapter() {
            const course = this.activeAdminCourse;
            const title = String(this.admin.chapterForm.title || "").trim();
            if (!course?.id || !title) return;
            this.busy = true;
            try {
                await this.request("POST", `/webapi/admin/courses/${course.id}/chapters`, {
                    title,
                    description: String(this.admin.chapterForm.description || "").trim(),
                    estimated_minutes: Number(this.admin.chapterForm.estimated_minutes) || 0,
                    learning_objectives: this.parseTextLines(this.admin.chapterForm.learning_objectives_text),
                    position: Number(this.admin.chapterForm.position) || null,
                });
                this.closeCourseChapterCreateModal();
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async saveCourseSection() {
            const chapterId = Number(this.admin.courseSectionForm.chapter_id) || Number(this.activeAdminCourseChapters[0]?.id) || 0;
            const title = String(this.admin.courseSectionForm.title || "").trim();
            if (!chapterId || !title) return;
            this.busy = true;
            try {
                await this.request("POST", `/webapi/admin/course-chapters/${chapterId}/sections`, {
                    title,
                    description: String(this.admin.courseSectionForm.description || "").trim(),
                    estimated_minutes: Number(this.admin.courseSectionForm.estimated_minutes) || 0,
                    position: Number(this.admin.courseSectionForm.position) || null,
                });
                this.closeCourseSectionCreateModal();
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
                this.scheduleAdminSortableRefresh();
            }
        },
        async updateCourseChapter(chapter = this.admin.courseChapterEditForm) {
            const chapterId = Number(chapter?.id) || 0;
            const title = String(chapter?.title || "").trim();
            if (!chapterId || !title) return;
            this.busy = true;
            try {
                await this.request("PATCH", `/webapi/admin/course-chapters/${chapterId}`, {
                    title,
                    description: String(chapter?.description || "").trim(),
                    estimated_minutes: Number(chapter?.estimated_minutes) || 0,
                    learning_objectives: this.parseTextLines(chapter?.learning_objectives_text),
                    position: Number(chapter?.position) || null,
                });
                this.success = "Chapter updated.";
                this.closeCourseChapterEditModal();
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async updateCourseSection(section = this.admin.courseSectionEditForm) {
            const sectionId = Number(section?.id) || 0;
            const title = String(section?.title || "").trim();
            if (!sectionId || !title) return;
            this.busy = true;
            try {
                await this.request("PATCH", `/webapi/admin/course-sections/${sectionId}`, {
                    title,
                    description: String(section?.description || "").trim(),
                    estimated_minutes: Number(section?.estimated_minutes) || 0,
                    position: Number(section?.position) || null,
                });
                this.success = "Section updated.";
                this.closeCourseSectionEditModal();
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async deleteCourseSection(section = this.admin.courseSectionEditForm) {
            const sectionId = Number(section?.id) || 0;
            if (!sectionId) return;
            const deletingPreview = Number(this.activeAdminCoursePreviewBlock?.section_id) === sectionId;
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("DELETE", `/webapi/admin/course-sections/${sectionId}`);
                this.success = "Section deleted.";
                this.closeCourseSectionEditModal();
                await this.loadAdmin();
                if (deletingPreview) this.admin.coursePreviewBlockId = 0;
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        courseBlockPayload() {
            const form = this.admin.courseBlockForm;
            const content = {};
            if (form.block_type === "project") {
                content.instructions = form.project_instructions || form.content_html || "";
                content.submission_type = "text";
            } else if (form.block_type === "discussion") {
                content.prompt = form.discussion_prompt || form.content_html || "";
            } else {
                content.html = form.content_html || "";
            }
            return {
                section_id: Number(form.section_id) || this.activeAdminCourseFirstSectionId,
                title: String(form.title || "").trim(),
                description: String(form.description || "").trim(),
                block_type: form.block_type || "rich_text",
                required: Boolean(form.required),
                content,
                estimated_minutes: Number(form.estimated_minutes) || 0,
                alt_text: String(form.alt_text || "").trim(),
                transcript: String(form.transcript || "").trim(),
                source_label: String(form.source_label || "").trim(),
                rubric: this.rubricFromText(form.rubric_text),
                completion_rule: String(form.completion_rule || "manual"),
                asset_id: Number(form.asset_id) || null,
                external_url: String(form.external_url || "").trim() || null,
                test_config_id: Number(form.test_config_id) || null,
                gate_type: form.block_type === "assessment" ? (form.gate_type || "inline") : "none",
                completion_threshold_percent: Number(form.completion_threshold_percent) || 95,
                strict_media: Boolean(form.strict_media),
                max_media_violations: Number(form.max_media_violations) || 0,
                xp_reward: Number(form.xp_reward) || 0,
            };
        },
        async saveCourseBlock() {
            this.syncCourseContentEditor();
            const payload = this.courseBlockPayload();
            if (!payload.section_id || !payload.title) {
                this.error = "Content item needs a section and title.";
                return;
            }
            const previewBlockId = Number(this.admin.courseBlockForm.id) || 0;
            this.clearNotices();
            this.busy = true;
            try {
                if (this.admin.courseBlockForm.id) {
                    await this.request("PATCH", `/webapi/admin/course-blocks/${this.admin.courseBlockForm.id}`, payload);
                    this.success = "Content item updated.";
                } else {
                    await this.request("POST", `/webapi/admin/course-sections/${payload.section_id}/blocks`, payload);
                    this.success = "Content item added.";
                }
                this.resetCourseBlockForm();
                await this.loadAdmin();
                if (previewBlockId) this.admin.coursePreviewBlockId = previewBlockId;
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async duplicateCourseBlock(block) {
            if (!block?.id) return;
            const payload = this.courseBlockPayloadFromBlock(block, Number(block.section_id), Number(block.position || 0) + 1);
            payload.title = `Copy of ${payload.title}`.slice(0, 220);
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("POST", `/webapi/admin/course-sections/${payload.section_id}/blocks`, payload);
                this.success = "Content item duplicated.";
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async deleteCourseBlock(block) {
            if (!block?.id) return;
            const deletingPreview = Number(this.admin.coursePreviewBlockId) === Number(block.id);
            this.busy = true;
            try {
                await this.request("DELETE", `/webapi/admin/course-blocks/${block.id}`);
                this.success = "Content item deleted.";
                await this.loadAdmin();
                if (deletingPreview) this.admin.coursePreviewBlockId = 0;
                this.resetCourseBlockForm();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async uploadCourseAsset(event) {
            const file = event?.target?.files?.[0];
            if (!file) return;
            this.admin.courseAssetUploading = true;
            try {
                const form = new FormData();
                form.append("file", file);
                const response = await fetch("/webapi/admin/assets/upload", {
                    method: "POST",
                    body: form,
                    credentials: "same-origin",
                });
                const data = await response.json().catch(() => ({}));
                if (!response.ok) throw new Error(data.detail || "Asset upload failed.");
                this.admin.courseBlockForm.asset_id = Number(data.id) || 0;
                this.admin.courseBlockForm.asset_label = data.filename || file.name;
                if (["image", "video", "file"].includes(this.admin.courseBlockForm.block_type)) {
                    this.admin.courseBlockForm.external_url = "";
                }
                this.success = "Asset uploaded.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.admin.courseAssetUploading = false;
                if (event?.target) event.target.value = "";
            }
        },
        prepareAssignmentForm(assignment = null) {
            this.admin.assignmentFormMode = assignment ? "update" : "create";
            this.admin.assignmentForm = {
                id: Number(assignment?.id) || 0,
                test_config_id: Number(assignment?.test_config_id) || Number(this.activeAdminTestConfig?.id) || 0,
                title: assignment?.title || "",
                deadline_at: assignment?.deadline_at ? String(assignment.deadline_at).slice(0, 16) : "",
                attempts_allowed: Number(assignment?.attempts_allowed) || 1,
                required: assignment ? Boolean(assignment.required) : true,
                pass_required: assignment ? Boolean(assignment.pass_required) : true,
                consume_credits: Boolean(assignment?.consume_credits),
                is_active: assignment ? Boolean(assignment.is_active) : true,
                user_ids: this.normalizedIdList(assignment?.user_ids || []),
                group_ids: this.normalizedIdList(assignment?.group_ids || []),
                user_ids_text: (assignment?.user_ids || []).join(", "),
                group_ids_text: (assignment?.group_ids || []).join(", "),
            };
            this.admin.assignmentUserSearch = "";
            this.admin.assignmentGroupSearch = "";
        },
        openCreateAssignmentModal() {
            this.prepareAssignmentForm();
            this.admin.assignmentModalOpen = true;
        },
        openEditAssignmentModal(assignment) {
            this.prepareAssignmentForm(assignment);
            this.admin.assignmentModalOpen = true;
        },
        closeAssignmentModal() {
            this.admin.assignmentModalOpen = false;
        },
        openCreateGroupModal() {
            this.admin.groupForm = { name: "", description: "", user_ids: [], user_ids_text: "" };
            this.admin.groupUserSearch = "";
            this.admin.groupModalOpen = true;
        },
        closeGroupModal() {
            this.admin.groupModalOpen = false;
        },
        async saveAssignment() {
            const form = this.admin.assignmentForm;
            const payload = {
                test_config_id: Number(form.test_config_id),
                title: String(form.title || "").trim(),
                deadline_at: form.deadline_at ? new Date(form.deadline_at).toISOString() : null,
                attempts_allowed: Number(form.attempts_allowed) || 1,
                required: Boolean(form.required),
                pass_required: Boolean(form.pass_required),
                consume_credits: Boolean(form.consume_credits),
                is_active: Boolean(form.is_active),
                user_ids: this.normalizedIdList(form.user_ids),
                group_ids: this.normalizedIdList(form.group_ids),
            };
            if (!payload.test_config_id || !payload.title) {
                this.error = "Assignment needs a test and title.";
                return;
            }
            if (!payload.user_ids.length && !payload.group_ids.length) {
                this.error = "Choose at least one user or group.";
                return;
            }
            this.clearNotices();
            this.busy = true;
            try {
                if (this.admin.assignmentFormMode === "update" && form.id) {
                    await this.request("PATCH", `/webapi/admin/assignments/${form.id}`, payload);
                    this.success = "Assignment updated.";
                } else {
                    await this.request("POST", "/webapi/admin/assignments", payload);
                    this.success = "Assignment created.";
                }
                await this.loadAdmin();
                this.prepareAssignmentForm();
                this.closeAssignmentModal();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async createCourseAssignment() {
            const course = this.activeAdminCourse;
            if (!course?.id) return;
            const title = `Course: ${course.title}`;
            const userIds = this.normalizedIdList(this.admin.assignmentForm.user_ids);
            const groupIds = this.normalizedIdList(this.admin.assignmentForm.group_ids);
            if (!userIds.length && !groupIds.length) {
                this.error = "Choose users or groups in the Assign tab first.";
                return;
            }
            this.busy = true;
            try {
                await this.request("POST", "/webapi/admin/learning-assignments", {
                    target_type: "course",
                    course_id: Number(course.id),
                    test_config_id: null,
                    title,
                    deadline_at: this.admin.assignmentForm.deadline_at ? new Date(this.admin.assignmentForm.deadline_at).toISOString() : null,
                    required: true,
                    pass_required: true,
                    consume_credits: false,
                    is_active: true,
                    user_ids: userIds,
                    group_ids: groupIds,
                });
                this.success = "Course assignment created.";
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async deleteAssignment(assignment) {
            if (!assignment?.id) return;
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("DELETE", `/webapi/admin/assignments/${assignment.id}`);
                this.success = "Assignment deleted.";
                await this.loadAdmin();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async saveGroup() {
            const payload = {
                name: String(this.admin.groupForm.name || "").trim(),
                description: String(this.admin.groupForm.description || "").trim(),
                user_ids: this.normalizedIdList(this.admin.groupForm.user_ids),
            };
            if (!payload.name) {
                this.error = "Group name is required.";
                return;
            }
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("POST", "/webapi/admin/groups", payload);
                this.success = "Group saved.";
                this.admin.groupForm = { name: "", description: "", user_ids: [], user_ids_text: "" };
                this.admin.groupUserSearch = "";
                await this.loadAdmin();
                this.closeGroupModal();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        openCsvImport() {
            this.admin.csvImport = {
                open: true,
                test_config_id: Number(this.activeAdminTestConfig?.id) || 0,
                file: null,
                result: null,
            };
        },
        closeCsvImport() {
            this.admin.csvImport.open = false;
        },
        handleCsvFile(event) {
            this.admin.csvImport.file = event?.target?.files?.[0] || null;
        },
        async submitCsvImport(dryRun = false) {
            if (!this.admin.csvImport.test_config_id || !this.admin.csvImport.file) {
                this.error = "Select a test and CSV file.";
                return;
            }
            this.clearNotices();
            this.busy = true;
            try {
                const form = new FormData();
                form.append("file", this.admin.csvImport.file);
                const response = await fetch(
                    `/webapi/admin/questions/import?test_config_id=${this.admin.csvImport.test_config_id}&dry_run=${dryRun ? "true" : "false"}`,
                    {
                        method: "POST",
                        credentials: "same-origin",
                        body: form,
                    },
                );
                const data = await response.json();
                if (!response.ok) throw new Error(data.detail || "CSV import failed.");
                this.admin.csvImport.result = data;
                if (!dryRun && !data.errors?.length) {
                    this.success = `Imported ${data.imported} questions.`;
                    await this.loadAdmin();
                }
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        exportQuestionsCsv() {
            const testId = Number(this.activeAdminTestConfig?.id) || 0;
            if (!testId) return;
            window.location.href = `/webapi/admin/questions/export?test_config_id=${testId}`;
        },
        downloadCsvTemplate() {
            window.location.href = "/webapi/admin/questions/import-template";
        },
        async setAwardVisibility(value) {
            this.clearNotices();
            this.busy = true;
            try {
                const user = await this.request("PATCH", "/webapi/profile/award-visibility", {
                    show_public_awards: Boolean(value),
                });
                if (this.profile?.profile?.user) {
                    this.profile.profile.user.show_public_awards = Boolean(user.show_public_awards);
                }
                if (this.me) {
                    this.me.show_public_awards = Boolean(user.show_public_awards);
                }
                this.settings.form.show_public_awards = Boolean(user.show_public_awards);
                this.success = "Achievement visibility updated.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async request(method, url, payload = null) {
            const options = {
                method,
                credentials: "same-origin",
                headers: {},
            };
            if (payload !== null) {
                options.headers["Content-Type"] = "application/json";
                options.body = JSON.stringify(payload);
            }

            const response = await fetch(url, options);
            let data = {};
            try {
                data = await response.json();
            } catch (_err) {
                data = {};
            }
            if (!response.ok) {
                if (response.status === 401) {
                    this.authenticated = false;
                    this.me = null;
                }
                throw new Error(data.detail || `Request failed (${response.status})`);
            }
            return data;
        },
        async bootstrap() {
            this.booting = true;
            this.clearNotices();
            try {
                const session = await this.request("GET", "/webapi/session");
                this.authenticated = Boolean(session.authenticated);
                this.me = session.me || null;
                this.view = this.pathToView(window.location.pathname);
                if (this.view === "admin" && !this.isAdmin) this.view = "dashboard";
                await this.loadForCurrentView();
                this.queueViewAnimation();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.booting = false;
                this.syncRouteState();
            }
        },
        async setView(view, fromPopState = false) {
            this.closeProfileMenu();
            this.hideProfileTooltip();
            if (view === "admin" && !this.isAdmin) {
                this.error = "Studio access required.";
                return;
            }
            if (this.testSession.active && view !== "test") {
                await this.reportTestViolation("attempted_navigation");
                window.history.pushState({}, "", "/test");
                return;
            }
            this.view = view;
            if (!fromPopState) {
                window.history.pushState({}, "", this.viewToPath(view));
            }
            await this.loadForCurrentView();
            this.queueViewAnimation();
        },
        async loadForCurrentView() {
            if (this.view === "publicProfile") {
                await this.loadPublicProfile();
                return;
            }
            if (!this.authenticated) return;
            if (this.view === "test") {
                if (!this.testSession.active && !this.testSession.result && !this.testSession.test) {
                    this.view = "dashboard";
                    window.history.replaceState({}, "", "/dashboard");
                    await this.loadDashboard();
                    this.error = "Start a test from the tests page.";
                }
                return;
            }
            if (this.view === "profile") {
                await this.loadProfile();
                return;
            }
            if (this.view === "settings") {
                await this.loadAccountSettings();
                return;
            }
            if (this.view === "course") {
                await this.loadCourseDetail();
                return;
            }
            if (this.view === "admin" && this.isAdmin) {
                await this.loadAdmin();
                return;
            }
            await this.loadDashboard();
        },
        async loginSubmit() {
            this.clearNotices();
            if (!this.login.username || !this.login.password) {
                this.error = "Please enter username/email and password.";
                return;
            }
            this.busy = true;
            try {
                const data = await this.request("POST", "/webapi/login", this.login);
                this.authenticated = true;
                this.me = data.me;
                this.login.password = "";
                this.success = "Welcome back.";
                if (this.view === "admin" && !this.isAdmin) this.view = "dashboard";
                window.history.replaceState({}, "", this.viewToPath(this.view));
                await this.loadForCurrentView();
                this.syncRouteState();
                this.queueViewAnimation();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async logout() {
            this.closeProfileMenu();
            this.clearNotices();
            try {
                await this.request("POST", "/webapi/logout", {});
            } catch (_err) {
                // ignore logout transport errors
            }
            this.authenticated = false;
            this.me = null;
            this.view = "dashboard";
            this.resetTestSession();
            this.dashboard.social_dashboard.tests = [];
            window.history.replaceState({}, "", "/");
        },
        async loadDashboard() {
            this.clearNotices();
            this.busy = true;
            try {
                const data = await this.request("GET", "/webapi/dashboard");
                this.dashboard = data;
                const activeTestIds = new Set(data.social_dashboard.tests.map((item) => String(item.id)));
                for (const testId of Object.keys(this.commentVisibleCounts)) {
                    if (!activeTestIds.has(testId)) {
                        delete this.commentVisibleCounts[testId];
                    }
                }
                for (const test of data.social_dashboard.tests) {
                    if (!Object.prototype.hasOwnProperty.call(this.commentDrafts, test.id)) {
                        this.commentDrafts[test.id] = "";
                    }
                    if (!Object.prototype.hasOwnProperty.call(this.commentVisibleCounts, test.id)) {
                        this.commentVisibleCounts[test.id] = 2;
                    }
                    this.commentVisibleCounts[test.id] = Math.max(2, this.commentVisibleCounts[test.id]);
                }
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async loadProfile() {
            this.clearNotices();
            this.busy = true;
            try {
                this.profile = await this.request("GET", "/webapi/profile");
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        triggerProfilePictureUpload() {
            const input = this.$refs.profilePictureInput;
            if (input) input.click();
        },
        triggerProfileBackgroundUpload() {
            const input = this.$refs.profileBackgroundInput;
            if (input) input.click();
        },
        triggerProfilePageBackgroundUpload() {
            const input = this.$refs.profilePageBackgroundInput;
            if (input) input.click();
        },
        async handleProfilePictureUpload(event) {
            const file = event?.target?.files?.[0] || null;
            if (!file) return;
            this.clearNotices();
            this.settings.profile_picture_uploading = true;
            this.busy = true;
            try {
                const form = new FormData();
                form.append("file", file);
                const response = await fetch("/webapi/account/profile-picture", {
                    method: "POST",
                    credentials: "same-origin",
                    body: form,
                });
                const data = await response.json();
                if (!response.ok) throw new Error(data.detail || "Profile image upload failed.");
                this.settings.form.profile_picture_url = data.profile_picture_url || "";
                this.settings.form.profile_picture_file_name = file.name || "Uploaded image";
                this.settings.form.profile_public = Boolean(data.profile_public);
                this.settings.form.show_public_awards = Boolean(data.show_public_awards);
                if (this.me) {
                    this.me.profile_picture_url = this.settings.form.profile_picture_url;
                }
                if (this.profile?.profile?.user) {
                    this.profile.profile.user.profile_picture_url = this.settings.form.profile_picture_url;
                }
                this.success = "Profile image uploaded.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.settings.profile_picture_uploading = false;
                this.busy = false;
                if (event?.target) event.target.value = "";
            }
        },
        removeProfilePicture() {
            this.settings.form.profile_picture_url = "";
            this.settings.form.profile_picture_file_name = "";
            const input = this.$refs.profilePictureInput;
            if (input) input.value = "";
        },
        async handleProfileBackgroundUpload(event) {
            const file = event?.target?.files?.[0] || null;
            if (!file) return;
            this.clearNotices();
            this.settings.profile_background_uploading = true;
            this.busy = true;
            try {
                const form = new FormData();
                form.append("file", file);
                const response = await fetch("/webapi/account/profile-background", {
                    method: "POST",
                    credentials: "same-origin",
                    body: form,
                });
                const data = await response.json();
                if (!response.ok) throw new Error(data.detail || "Profile background upload failed.");
                this.settings.form.public_profile_background_url = data.public_profile_background_url || "";
                this.settings.form.public_profile_background_file_name = file.name || "Uploaded banner";
                this.success = "Banner image uploaded.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.settings.profile_background_uploading = false;
                this.busy = false;
                if (event?.target) event.target.value = "";
            }
        },
        removeProfileBackground() {
            this.settings.form.public_profile_background_url = "";
            this.settings.form.public_profile_background_file_name = "";
            const input = this.$refs.profileBackgroundInput;
            if (input) input.value = "";
        },
        async handleProfilePageBackgroundUpload(event) {
            const file = event?.target?.files?.[0] || null;
            if (!file) return;
            this.clearNotices();
            this.settings.profile_page_background_uploading = true;
            this.busy = true;
            try {
                const form = new FormData();
                form.append("file", file);
                const response = await fetch("/webapi/account/profile-page-background", {
                    method: "POST",
                    credentials: "same-origin",
                    body: form,
                });
                const data = await response.json();
                if (!response.ok) throw new Error(data.detail || "Profile page background upload failed.");
                this.settings.form.public_profile_page_background_url = data.public_profile_page_background_url || "";
                this.settings.form.public_profile_page_background_file_name = file.name || "Uploaded background";
                this.success = "Profile page background uploaded.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.settings.profile_page_background_uploading = false;
                this.busy = false;
                if (event?.target) event.target.value = "";
            }
        },
        removeProfilePageBackground() {
            this.settings.form.public_profile_page_background_url = "";
            this.settings.form.public_profile_page_background_file_name = "";
            const input = this.$refs.profilePageBackgroundInput;
            if (input) input.value = "";
        },
        async loadAccountSettings() {
            this.clearNotices();
            this.settings.loading = true;
            this.busy = true;
            try {
                const settings = await this.request("GET", "/webapi/account/settings");
                this.settings.form = this.accountSettingsForm(settings);
                this.scheduleSettingsSortableRefresh();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.settings.loading = false;
                this.busy = false;
            }
        },
        async saveAccountSettings() {
            this.clearNotices();
            this.settings.saving = true;
            this.busy = true;
            try {
                const previous = this.settings.form;
                const settings = await this.request("PATCH", "/webapi/account/settings", this.accountSettingsPayload());
                this.settings.form = this.accountSettingsForm(settings, previous);
                this.applyAccountSettingsToUser(this.me);
                this.applyAccountSettingsToUser(this.profile?.profile?.user);
                this.scheduleSettingsSortableRefresh();
                this.success = "Account settings saved.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.settings.saving = false;
                this.busy = false;
            }
        },
        async loadPublicProfile() {
            this.clearNotices();
            const username = String(this.publicProfile.username || "").trim();
            if (!username) {
                this.publicProfile.data = null;
                this.error = "User profile not found.";
                return;
            }
            this.publicProfile.loading = true;
            try {
                this.publicProfile.data = await this.request("GET", `/webapi/public-profile/${encodeURIComponent(username)}`);
            } catch (error) {
                this.publicProfile.data = null;
                this.error = error.message;
            } finally {
                this.publicProfile.loading = false;
            }
        },
        async postComment(testConfigId) {
            const content = (this.commentDrafts[testConfigId] || "").trim();
            if (!content) {
                this.error = "Note cannot be empty.";
                return;
            }
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("POST", `/webapi/community/comments/${testConfigId}`, { content });
                this.commentDrafts[testConfigId] = "";
                this.success = "Note posted.";
                await this.loadDashboard();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async toggleFollow(userId, currentlyFollowing) {
            this.clearNotices();
            this.busy = true;
            try {
                if (currentlyFollowing) {
                    await this.request("DELETE", `/webapi/community/follow/${userId}`);
                    this.success = "User unfollowed.";
                } else {
                    await this.request("POST", `/webapi/community/follow/${userId}`);
                    this.success = "Now following user.";
                }
                await this.loadDashboard();
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async loadAdmin() {
            this.clearNotices();
            this.busy = true;
            try {
                const data = await this.request("GET", "/webapi/admin/overview");
                this.admin.users = data.users || [];
                this.admin.sections = (data.sections || []).map((item) => ({
                    ...item,
                    questions_per_attempt: Number(item.questions_per_attempt) || 0,
                    shuffle_questions: Boolean(item.shuffle_questions),
                    position: Number(item.position) || 1,
                }));
                this.admin.questions = data.questions || [];
                this.admin.assignments = data.assignments || [];
                this.admin.learning_assignments = data.learning_assignments || [];
                this.admin.groups = data.groups || [];
                this.admin.courses = (data.courses || []).map((course) => this.normalizeCourse(course));
                this.admin.test_configs = (data.test_configs || []).map((item) => ({
                    ...item,
                    duration_minutes: Math.max(1, Math.floor(Number(item.duration_seconds || 0) / 60)),
                    questions_per_attempt: Number(item.questions_per_attempt) || 0,
                    shuffle_options: Boolean(item.shuffle_options),
                    max_cheat_violations: Number(item.max_cheat_violations) || 3,
                }));
                if (!["tests", "courses", "users", "analytics", "assignments"].includes(this.admin.activeTab)) {
                    this.admin.activeTab = "tests";
                }
                const availableCourseIds = new Set(this.admin.courses.map((item) => Number(item.id)));
                const keepCourseCreate = this.admin.courseModalOpen && this.admin.courseFormMode === "create";
                if (!availableCourseIds.has(Number(this.admin.selectedCourseId))) {
                    this.admin.selectedCourseId = keepCourseCreate ? 0 : (this.admin.courses.length ? this.admin.courses[0].id : 0);
                }
                if (this.admin.activeTab === "courses" && !this.admin.courseModalOpen) {
                    if (this.activeAdminCourse) this.prepareCourseForm(this.activeAdminCourse);
                    else this.clearCourseEditor();
                    this.prepareCourseLaunchForm(this.activeAdminCourse || null);
                    await this.refreshActiveCourseBuilderTabData();
                }
                const availableConfigIds = new Set(this.admin.test_configs.map((item) => item.id));
                if (!availableConfigIds.has(Number(this.admin.selectedTestConfigId))) {
                    this.admin.selectedTestConfigId = this.admin.test_configs.length ? this.admin.test_configs[0].id : 0;
                }
                const availableQuestionConfigIds = new Set(this.admin.test_configs.map((item) => item.id));
                if (!availableQuestionConfigIds.has(Number(this.admin.questionForm.test_config_id))) {
                    this.admin.questionForm.test_config_id = this.admin.test_configs.length ? this.admin.test_configs[0].id : 0;
                }
                if (this.admin.activeTab === "tests" && this.admin.selectedTestConfigId) {
                    await this.refreshTestAccess();
                }
                const activeQuestionIds = new Set(this.admin.questions.map((item) => Number(item.id)));
                this.admin.selectedQuestionIds = this.admin.selectedQuestionIds.filter((item) => activeQuestionIds.has(Number(item)));
                this.pruneAdminCollapsedSections();
                if (this.admin.testFormMode === "update") {
                    const fresh = this.admin.test_configs.find((item) => item.id === this.admin.testForm.id);
                    if (fresh) {
                        this.prepareEditTest(fresh);
                    } else {
                        this.admin.testFormMode = "create";
                        this.resetAdminTestForm();
                    }
                }
                const availableUserIds = new Set(this.admin.users.map((item) => item.id));
                if (!availableUserIds.has(Number(this.admin.selectedUserId))) {
                    this.admin.selectedUserId = this.admin.users.length ? this.admin.users[0].id : 0;
                    this.admin.selectedUserStats = null;
                    this.admin.selectedUserAttemptId = 0;
                }
                if (
                    this.admin.selectedUserStats &&
                    Number(this.admin.selectedUserStats.user?.id) !== Number(this.admin.selectedUserId)
                ) {
                    this.admin.selectedUserStats = null;
                    this.admin.selectedUserAttemptId = 0;
                }
                if (this.admin.activeTab === "users" && this.admin.selectedUserId && !this.admin.selectedUserStats) {
                    await this.selectUser({ silent: true });
                }
                if (this.admin.activeTab === "analytics") {
                    await this.loadQuestionAnalytics();
                }
                if (this.admin.activeTab === "assignments") {
                    this.prepareAssignmentForm();
                }
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
                this.scheduleAdminSortableRefresh();
            }
        },
        async createUser() {
            this.clearNotices();
            const form = this.admin.createUser;
            if (!form.username || !form.email || !form.password) {
                this.error = "Username, email and password are required.";
                return;
            }
            this.busy = true;
            try {
                const created = await this.request("POST", "/webapi/admin/users", form);
                this.admin.createUser = {
                    username: "",
                    email: "",
                    password: "",
                    role: "user",
                    credits: 0,
                };
                await this.loadAdmin();
                const createdId = Number(created?.id || 0);
                if (createdId) {
                    this.admin.selectedUserId = createdId;
                    await this.selectUser({ silent: true });
                }
                this.closeUserModal();
                this.success = "User created successfully.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async selectUser(options = {}) {
            if (!this.admin.selectedUserId) {
                this.admin.selectedUserStats = null;
                this.admin.selectedUserAttemptId = 0;
                return;
            }
            if (!options.silent) this.clearNotices();
            this.busy = true;
            try {
                const data = await this.request("GET", `/webapi/admin/users/${this.admin.selectedUserId}/stats`);
                this.admin.selectedUserStats = data;
                const attempts = data.attempts || [];
                const selectedAttemptId = Number(this.admin.selectedUserAttemptId);
                if (selectedAttemptId && !attempts.some((item) => Number(item.id) === selectedAttemptId)) {
                    this.admin.selectedUserAttemptId = 0;
                }
                this.admin.editUser = {
                    username: data.user.username,
                    email: data.user.email,
                    role: data.user.role,
                    credits: data.user.credits,
                    is_active: data.user.is_active,
                    password: "",
                    credits_to_add: 1,
                };
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async saveUser() {
            if (!this.admin.selectedUserId || !this.admin.selectedUserStats) return;
            this.clearNotices();
            this.busy = true;
            try {
                const payload = { ...this.admin.editUser };
                delete payload.credits_to_add;
                delete payload.role;
                if (!payload.password) delete payload.password;
                await this.request("PATCH", `/webapi/admin/users/${this.admin.selectedUserId}`, payload);
                await this.loadAdmin();
                await this.selectUser({ silent: true });
                this.closeUserModal();
                this.success = "User updated.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
        async addCredits() {
            if (!this.admin.selectedUserId || !this.admin.editUser.credits_to_add) return;
            this.clearNotices();
            this.busy = true;
            try {
                await this.request("PATCH", `/webapi/admin/users/${this.admin.selectedUserId}/credits`, {
                    credits_to_add: Number(this.admin.editUser.credits_to_add),
                });
                await this.loadAdmin();
                await this.selectUser({ silent: true });
                this.success = "Credits added.";
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
            }
        },
    },
    async mounted() {
        this.initTheme();
        this.initMotionSystem();
        window.addEventListener("popstate", async () => {
            if (this.testSession.active && !this.testSession.result) {
                await this.reportTestViolation("browser_navigation");
                window.history.pushState({}, "", "/test");
                return;
            }
            const target = this.pathToView(window.location.pathname);
            await this.setView(target, true);
        });
        document.addEventListener("visibilitychange", this.handleTestVisibilityChange);
        window.addEventListener("blur", this.handleTestWindowBlur);
        window.addEventListener("pagehide", this.handleTestPageHide);
        document.addEventListener("contextmenu", this.handleBlockedTestAction);
        document.addEventListener("copy", this.handleBlockedTestAction);
        document.addEventListener("paste", this.handleBlockedTestAction);
        document.addEventListener("keydown", this.handleGlobalKeydown, true);
        await this.bootstrap();
        this.scheduleAdminSortableRefresh();
        this.scheduleSettingsSortableRefresh();
    },
    beforeUnmount() {
        this.clearAllNotificationTimers();
        this.clearTestTimer();
        this.destroyMotionSystem();
        this.destroyAdminSortables();
        this.destroySettingsSortables();
        if (this._coursePreviewResizeCleanup) this._coursePreviewResizeCleanup();
        document.removeEventListener("visibilitychange", this.handleTestVisibilityChange);
        window.removeEventListener("blur", this.handleTestWindowBlur);
        window.removeEventListener("pagehide", this.handleTestPageHide);
        document.removeEventListener("contextmenu", this.handleBlockedTestAction);
        document.removeEventListener("copy", this.handleBlockedTestAction);
        document.removeEventListener("paste", this.handleBlockedTestAction);
        document.removeEventListener("keydown", this.handleGlobalKeydown, true);
    },
}).mount("#app");
