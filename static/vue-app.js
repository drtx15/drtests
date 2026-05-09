const { createApp } = Vue;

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
                max_violations: 3,
                violation_count: 0,
                last_violation_at: 0,
                security_message: "",
                questions: [],
                current_index: 0,
                answers: {},
                result: null,
                timer_id: null,
            },
            dashboard: {
                profile: {
                    user: { credits: 0 },
                    tests_done: 0,
                    success_rate_percent: 0,
                },
                social_dashboard: {
                    tests: [],
                    active_users: [],
                    recent_results: [],
                    following_user_ids: [],
                },
                comments_by_test: {},
            },
            profile: {
                profile: {
                    user: { username: "", email: "", credits: 0 },
                    tests_done: 0,
                    passed_tests: 0,
                    failed_tests: 0,
                    success_rate_percent: 0,
                },
                my_results: [],
            },
            admin: {
                users: [],
                test_configs: [],
                sections: [],
                questions: [],
                activeTab: "tests",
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
                selectedUserId: 0,
                selectedUserAttemptId: 0,
                selectedQuestionIds: [],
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
            return this.me && (this.me.role === "admin" || this.me.role === "super_admin");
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
            return Object.keys(this.testSession.answers || {}).length;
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
            const activeTests = this.dashboard?.social_dashboard?.tests?.length || 0;
            const credits = Number(user.credits) || 0;
            return {
                testsDone,
                successRate,
                passed,
                failed,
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
                testsDone: Number(profile.tests_done) || 0,
                passed: Number(profile.passed_tests) || 0,
                failed: Number(profile.failed_tests) || 0,
                successRate: Number(profile.success_rate_percent) || 0,
            };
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
                passed: current.filter((item) => item.passed && !item.disqualified).length,
                failed: current.filter((item) => !item.passed && !item.disqualified).length,
                disqualified: current.filter((item) => item.disqualified).length,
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
                if (item.disqualified) bucket.disqualified += 1;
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
            ];
            for (const item of results) {
                if (item.disqualified) counts[2].count += 1;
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
    methods: {
        pathToView(pathname) {
            if (pathname === "/profile") return "profile";
            if (pathname === "/test") return "test";
            if (pathname === "/admin") return "admin";
            return "dashboard";
        },
        viewToPath(view) {
            if (view === "profile") return "/profile";
            if (view === "test") return "/test";
            if (view === "admin") return "/admin";
            return "/dashboard";
        },
        clearNotices() {
            this.error = "";
            this.success = "";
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
                `Passed / failed / disqualified: ${day.passed} / ${day.failed} / ${day.disqualified}`,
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
        userInitials(username) {
            const text = String(username || "").trim();
            if (!text) return "?";
            const parts = text.split(/\s+/).filter(Boolean);
            if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
            return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
        },
        avatarStyle(username) {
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
                max_violations: 3,
                violation_count: 0,
                last_violation_at: 0,
                security_message: "",
                questions: [],
                current_index: 0,
                answers: {},
                result: null,
                timer_id: null,
            };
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
                const payload = await this.request("POST", `/webapi/tests/start/${selectedTest.id}`);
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
                    max_violations: Number(payload.max_cheat_violations) || 3,
                    violation_count: 0,
                    last_violation_at: 0,
                    security_message: "Secure mode active. Keep this window focused until you submit.",
                    questions: payload.questions || [],
                    current_index: 0,
                    answers: {},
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
        },
        toggleMultipleAnswer(question, optionIndex, checked) {
            if (!question) return;
            const current = new Set(Array.isArray(this.testSession.answers[question.id]) ? this.testSession.answers[question.id] : []);
            if (checked) current.add(optionIndex);
            else current.delete(optionIndex);
            this.testSession.answers[question.id] = Array.from(current).sort((a, b) => a - b);
        },
        openAnswerValue(question) {
            return String(this.testSession.answers[question?.id] || "");
        },
        setOpenAnswer(question, value) {
            if (!question) return;
            this.testSession.answers[question.id] = String(value || "");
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
            }
        },
        handleTestWindowBlur() {
            this.reportTestViolation("window_blur");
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
        goToTestQuestion(index) {
            if (index < 0 || index >= this.testSession.questions.length) return;
            this.testSession.current_index = index;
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
            this.testSession.submit_confirm_open = false;
            this.testSession.submitting = true;
            this.busy = true;
            try {
                const result = await this.request("POST", `/webapi/tests/submit/${this.testSession.attempt_id}`, {
                    answers: this.testSession.answers,
                });
                this.clearTestTimer();
                this.testSession.result = result;
                this.testSession.active = false;
                await this.loadDashboard();
                this.success = reason === "timer" ? "Time is up. Test submitted." : "Test submitted.";
            } catch (error) {
                this.error = error.message;
                if (reason !== "timer") this.startTestTimer();
            } finally {
                this.testSession.submitting = false;
                this.busy = false;
            }
        },
        selectAdminTest(testConfigId) {
            this.admin.selectedTestConfigId = Number(testConfigId) || 0;
            this.clearSelectedQuestions();
        },
        async selectAdminTab(tab) {
            this.admin.activeTab = tab;
            if (tab === "users" && this.admin.selectedUserId && !this.admin.selectedUserStats) {
                await this.selectUser({ silent: true });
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
            if (item?.disqualified) return "Disqualified";
            return `${Number(item?.score) || 0}/${this.scoreTotal(item)}`;
        },
        resultStatusText(item) {
            if (item?.disqualified) return "Disqualified";
            return item?.passed ? "Passed" : "Failed";
        },
        resultChipClass(item) {
            if (item?.disqualified) return "dq";
            return item?.passed ? "pass" : "fail";
        },
        adminAttemptStatusText(item) {
            const status = String(item?.status || "");
            if (status === "in_progress") return "In progress";
            if (item?.disqualified) return "Disqualified";
            return item?.passed ? "Passed" : "Failed";
        },
        adminAttemptChipClass(item) {
            const status = String(item?.status || "");
            if (status === "in_progress") return "neutral";
            if (item?.disqualified) return "dq";
            return item?.passed ? "pass" : "fail";
        },
        adminAttemptScoreLabel(item) {
            if (!item) return "-";
            if (item.disqualified) return "Disqualified";
            return `${Number(item.score) || 0}/${this.scoreTotal(item)}`;
        },
        adminAttemptPercent(item) {
            if (!item) return "0.00";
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
                is_active: true,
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
            };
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
                if (this.admin.testFormMode === "update" && form.id) {
                    await this.request("PATCH", `/webapi/admin/test-configs/${form.id}`, {
                        topic_name: form.topic_name,
                        level_name: form.level_name,
                        duration_minutes: Number(form.duration_minutes),
                        passing_percent: Number(form.passing_percent),
                        questions_per_attempt: Number(form.questions_per_attempt) || 0,
                        shuffle_options: Boolean(form.shuffle_options),
                        max_cheat_violations: penaltyLimit,
                        is_active: Boolean(form.is_active),
                    });
                    this.success = "Test updated.";
                    await this.loadAdmin();
                    const fresh = this.admin.test_configs.find((item) => item.id === form.id);
                    if (fresh) this.prepareEditTest(fresh);
                } else {
                    const created = await this.request("POST", "/webapi/admin/test-configs", {
                        topic_name: form.topic_name,
                        level_name: form.level_name,
                        duration_minutes: Number(form.duration_minutes),
                        passing_percent: Number(form.passing_percent),
                        questions_per_attempt: Number(form.questions_per_attempt) || 0,
                        shuffle_options: Boolean(form.shuffle_options),
                        max_cheat_violations: penaltyLimit,
                        is_active: Boolean(form.is_active),
                    });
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
                if (this.authenticated) {
                    await this.loadForCurrentView();
                }
            } catch (error) {
                this.error = error.message;
            } finally {
                this.booting = false;
            }
        },
        async setView(view, fromPopState = false) {
            this.closeProfileMenu();
            this.hideProfileTooltip();
            if (view === "admin" && !this.isAdmin) {
                this.error = "Admin access required.";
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
        },
        async loadForCurrentView() {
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
                this.admin.test_configs = (data.test_configs || []).map((item) => ({
                    ...item,
                    duration_minutes: Math.max(1, Math.floor(Number(item.duration_seconds || 0) / 60)),
                    questions_per_attempt: Number(item.questions_per_attempt) || 0,
                    shuffle_options: Boolean(item.shuffle_options),
                    max_cheat_violations: Number(item.max_cheat_violations) || 3,
                }));
                if (!["tests", "users"].includes(this.admin.activeTab)) {
                    this.admin.activeTab = "tests";
                }
                const availableConfigIds = new Set(this.admin.test_configs.map((item) => item.id));
                if (!availableConfigIds.has(Number(this.admin.selectedTestConfigId))) {
                    this.admin.selectedTestConfigId = this.admin.test_configs.length ? this.admin.test_configs[0].id : 0;
                }
                const availableQuestionConfigIds = new Set(this.admin.test_configs.map((item) => item.id));
                if (!availableQuestionConfigIds.has(Number(this.admin.questionForm.test_config_id))) {
                    this.admin.questionForm.test_config_id = this.admin.test_configs.length ? this.admin.test_configs[0].id : 0;
                }
                const activeQuestionIds = new Set(this.admin.questions.map((item) => Number(item.id)));
                this.admin.selectedQuestionIds = this.admin.selectedQuestionIds.filter((item) => activeQuestionIds.has(Number(item)));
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
            } catch (error) {
                this.error = error.message;
            } finally {
                this.busy = false;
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
                if (this.admin.selectedUserStats.user.role === "super_admin") {
                    delete payload.role;
                }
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
        document.addEventListener("keydown", this.handleTestKeydown, true);
        await this.bootstrap();
    },
    beforeUnmount() {
        this.clearTestTimer();
        document.removeEventListener("visibilitychange", this.handleTestVisibilityChange);
        window.removeEventListener("blur", this.handleTestWindowBlur);
        window.removeEventListener("pagehide", this.handleTestPageHide);
        document.removeEventListener("contextmenu", this.handleBlockedTestAction);
        document.removeEventListener("copy", this.handleBlockedTestAction);
        document.removeEventListener("paste", this.handleBlockedTestAction);
        document.removeEventListener("keydown", this.handleTestKeydown, true);
    },
}).mount("#app");
