# Implementation Plan: RC International Repo Health Agent Coordination

Generated: 2026-04-01

## Goal

Design and implement a two-platform agent coordination system where NanoClaw and Hermes Agent each own distinct repo health responsibilities across RC International's 57 repos. The goal is zero unnoticed CI failures, full CLAUDE.md coverage, dependency freshness, and automated remediation — all within VPS resource constraints.

## Research Summary

**NanoClaw strengths:** Claude Code CLI (strong at code understanding and fixes), Discord messaging built-in, SQLite-backed scheduling, Code Healer for targeted remediation, per-group CLAUDE.md and skills, MCP tools for self-management. Already running and familiar.

**Hermes Agent strengths:** Persistent memory with auto-generated skills, 40+ built-in tools (web search, browser, vision), unified multi-channel messaging gateway, isolated subagents, natural language scheduling, MIT licensed. Uses Hermes model family (not Claude).

**Key constraint:** Both run on the same VPS. systemd caps at 6G per service, ProcessLimiter per-user 15 / global 40. Concurrent heavy workloads from both platforms risk swap exhaustion (the nanoclaw incident pattern).

**Design principle:** Assign each platform work that plays to its model strengths. Claude Code excels at code understanding, test writing, and PR creation. Hermes excels at monitoring dashboards, web scraping for dependency info, and multi-channel notification routing.

## Division of Responsibilities

### NanoClaw Owns: Code-Touching Remediation

NanoClaw runs Claude Code, which is the stronger model for code analysis and repair. It should own everything that requires reading, understanding, or modifying source code.

| Responsibility | Why NanoClaw |
|---|---|
| CI failure diagnosis and auto-fix PRs | Claude Code understands error logs, test failures, build configs |
| CLAUDE.md generation for repos missing it | Requires reading repo structure, understanding conventions |
| Code Healer workflows (via `[HEAL:<profileId>]`) | Built-in feature, already designed for this |
| Dependency update PRs | Needs to understand breaking changes, update code |
| Shared CI (`rc-international/ci`) validation | Must parse reusable workflow YAML, understand cross-repo impact |
| Test scaffolding for repos with no CI | Must generate meaningful test files |

### Hermes Owns: Monitoring, Reporting, and Routing

Hermes has persistent memory, web tools, and multi-channel messaging. It should own everything that requires polling external state, building dashboards, and routing notifications.

| Responsibility | Why Hermes |
|---|---|
| GitHub API polling for CI status across all 57 repos | Web tools, persistent memory for tracking state changes |
| Dependency staleness scanning (GitHub API / advisory DBs) | Web search tools, no code changes needed |
| Daily/weekly health digest reports | Natural language scheduling, multi-channel output |
| Alert routing and escalation | Unified messaging gateway (Discord + Telegram + Email) |
| Repo inventory management (new repos, archived repos) | Persistent memory tracks org changes |
| SLA tracking (time-to-fix for CI failures) | Memory persistence across sessions |

### Shared Interface: The Handoff Protocol

Hermes detects problems. NanoClaw fixes them. The handoff mechanism:

1. Hermes writes a structured issue to a designated GitHub repo (`rc-international/repo-health`) with labels
2. NanoClaw's scheduled task polls that repo for new issues labeled `auto-fix`
3. NanoClaw picks up the issue, attempts remediation, posts results back
4. Hermes monitors the issue for resolution, escalates if stale

Alternative (simpler, phase 1): Hermes sends a Discord message to a `#repo-health` channel that NanoClaw monitors. NanoClaw's group is configured to watch that channel.

## NanoClaw Configuration

### Groups

Create 3 NanoClaw groups to isolate concerns and stay within process limits:

**Group 1: `repo-health-fixer`**
- Purpose: Receives fix requests, creates PRs
- CLAUDE.md: Contains RC International coding conventions, PR template, branch naming
- Skills: `ci-diagnosis`, `dependency-update`, `test-scaffold`
- Scheduled tasks: Poll `#repo-health-fixes` Discord channel every 30 min

**Group 2: `claude-md-generator`**
- Purpose: Generates and maintains CLAUDE.md files across repos
- CLAUDE.md: Contains CLAUDE.md template, org-wide conventions
- Skills: `claude-md-template`, `repo-analysis`
- Scheduled tasks: Weekly scan (Sunday 02:00 CAT) — check all repos, generate PRs for missing/stale CLAUDE.md

**Group 3: `code-healer`**
- Purpose: Runs Code Healer workflows for persistent CI failures
- CLAUDE.md: Contains service profiles, known failure patterns
- Skills: `heal-ci`, `log-parser`
- Scheduled tasks: Daily at 06:00 CAT — run `[HEAL:<profileId>]` for each repo with active CI failure

### Scheduled Tasks (NanoClaw MCP)

```
# Group: repo-health-fixer
schedule_task({
  name: "poll-fix-requests",
  cron: "*/30 * * * *",
  timezone: "Africa/Harare",
  prompt: "Check #repo-health-fixes for new fix requests. For each unresolved request, clone the repo, diagnose the issue, create a fix branch, push, and open a PR. Report results back to the channel."
})

# Group: claude-md-generator
schedule_task({
  name: "claude-md-coverage",
  cron: "0 2 * * 0",
  timezone: "Africa/Harare",
  prompt: "List all repos in rc-international org. For each repo missing CLAUDE.md, clone it, analyze the project structure, generate an appropriate CLAUDE.md following our template, and open a PR. Skip archived repos."
})

# Group: code-healer
schedule_task({
  name: "heal-persistent-failures",
  cron: "0 6 * * *",
  timezone: "Africa/Harare",
  prompt: "[HEAL:nanoclaw] [HEAL:fcast] [HEAL:admagic] [HEAL:recce] Check each repo's CI status. For any still-failing, pull logs, diagnose root cause, and attempt a fix PR. Report to #repo-health channel."
})

# Group: repo-health-fixer
schedule_task({
  name: "shared-ci-validation",
  cron: "0 4 * * 1",
  timezone: "Africa/Harare",
  prompt: "Clone rc-international/ci. Review all reusable workflows. Check that each workflow has at least basic input validation. Run any existing tests. If none exist, generate a test workflow that validates the shared actions. Open a PR with findings."
})
```

### NanoClaw Skills to Create

**`ci-diagnosis/SKILL.md`**
- Parse GitHub Actions log output
- Identify common failure patterns: expired tokens, version mismatches, missing deps, flaky tests
- Map failure type to fix strategy
- Template for fix PRs with clear description of what failed and why

**`dependency-update/SKILL.md`**
- Check for outdated dependencies (npm outdated, pip list --outdated)
- Assess breaking change risk from changelogs
- Create update PRs with test verification
- Handle lock file regeneration

**`claude-md-template/SKILL.md`**
- Standard CLAUDE.md template for RC International repos
- Sections: project overview, setup instructions, testing, architecture, conventions
- Auto-detect: language, framework, test runner, CI setup
- Populate template from repo analysis

## Hermes Configuration

### Deployment

- **Execution mode:** Docker (isolated from NanoClaw containers)
- **systemd unit:** `hermes-agent.service` with `MemoryMax=4G`, `MemoryHigh=3G`, `TasksMax=128`
- **Model backend:** Connect to Nous Portal or OpenRouter (avoid local model inference — saves VPS RAM)
- **Messaging:** Discord primary, Telegram secondary, Email for escalations

### Persistent Skills (Hermes will auto-generate, but seed these)

**`github-org-monitor`**
- Poll GitHub API for rc-international org
- Track: repo count, CI workflow status per repo, last commit date, open PRs/issues
- Maintain state in persistent memory: what changed since last check

**`ci-failure-tracker`**
- For each repo, track CI status transitions (pass -> fail, fail -> pass)
- Calculate time-in-failure for each repo
- Escalate if time-in-failure exceeds thresholds

**`dependency-scanner`**
- Use GitHub API to read dependency manifests (package.json, pyproject.toml, Gemfile)
- Cross-reference with GitHub Advisory Database for known vulnerabilities
- Track dependency age (days since last update to each dep)

**`health-digest-generator`**
- Compile weekly digest from all tracked data
- Format: markdown with sections per repo status category
- Distribute via Discord + Email

### Hermes Scheduled Tasks

```
# Every 15 minutes: CI status poll
"Check GitHub Actions status for all rc-international repos.
 Compare with last known state.
 If any repo transitioned from pass to fail: alert #repo-health-alerts (Discord)
 and create an issue in rc-international/repo-health labeled 'auto-fix'.
 If any repo transitioned from fail to pass: post resolution in #repo-health-alerts."

# Daily 08:00 CAT: Morning health briefing
"Generate a morning health briefing for rc-international:
 - Repos with failing CI (and how long)
 - PRs open from automated fixes (pending review)
 - Dependency advisories from last 24h
 - Repos with no CI coverage
 Post to #repo-health-daily (Discord) and send via Telegram."

# Weekly Friday 16:00 CAT: Weekly digest
"Generate weekly repo health digest:
 - CI failure/fix summary (what broke, what got fixed, time-to-fix)
 - CLAUDE.md coverage percentage
 - Dependency staleness report (repos with deps >6 months old)
 - New repos added to org
 - SLA compliance (target: CI failures fixed within 48h)
 Send to Discord #repo-health-weekly and email."

# Daily 03:00 CAT: Dependency vulnerability scan
"Scan all rc-international repos for dependency vulnerabilities.
 Check GitHub Advisory Database and npm/PyPI advisory feeds.
 For critical/high severity: alert immediately via Discord + Email.
 For medium/low: include in daily briefing.
 Create issue in rc-international/repo-health for each new vulnerability."

# Weekly Monday 01:00 CAT: Repo inventory sync
"List all repos in rc-international org via GitHub API.
 Compare with known inventory in memory.
 Flag: new repos (need CI + CLAUDE.md), archived repos, repos with no commits in 90 days.
 Update persistent memory with current state."
```

## Alerting Pipeline

### Flow: Detection to Resolution

```
[Hermes: CI poll every 15min]
    |
    v
[Failure detected] --> [Discord #repo-health-alerts]
    |                        |
    v                        v
[GitHub issue created]   [wilco-notify --level warning]
    |
    v
[NanoClaw: polls issues every 30min]
    |
    v
[Code Healer diagnoses + creates fix PR]
    |
    v
[PR opened] --> [Discord #repo-health-fixes: "Fix PR ready for review"]
    |
    v
[Hermes: tracks issue resolution]
    |
    +--> [Resolved within 48h] --> [Close issue, log SLA met]
    |
    +--> [Not resolved in 48h] --> [Escalate: wilco-notify --level error --title "CI SLA breach"]
                                   [Email + Discord + Desktop notification]
```

### Alert Levels

| Condition | Level | Channel | wilco-notify |
|---|---|---|---|
| CI failure detected (first occurrence) | Warning | Discord #repo-health-alerts | `--level warning` |
| CI failure persists >48h | Error | Discord + Email + Desktop | `--level error --title "CI SLA breach: <repo>"` |
| Critical dependency vulnerability | Error | Discord + Email + Desktop | `--level error --title "CVE: <id>"` |
| Medium dependency vulnerability | Info | Discord daily briefing | No |
| Fix PR created | Info | Discord #repo-health-fixes | No |
| Fix PR merged, CI green | Info | Discord #repo-health-alerts | No |
| Shared CI repo changed | Warning | Discord #repo-health-alerts | `--level warning` |

### wilco-notify Integration

NanoClaw containers do not have wilco-notify. Two options:

**Option A (recommended):** Create a NanoClaw skill that sends alerts via Discord (already built-in via `send_message` MCP tool). Hermes handles wilco-notify for email/desktop alerts since it runs on the host.

**Option B:** Mount wilco-notify into NanoClaw containers. Adds complexity, deferred to phase 2.

## Resource Constraints Strategy

### Process Budget (VPS: 6G per service, global cap 40)

| Platform | Max Concurrent Processes | Memory Budget | Notes |
|---|---|---|---|
| NanoClaw | 3 groups, 1 active container at a time | 6G (systemd limit) | Queue tasks, don't parallelize |
| Hermes | 1 main + 2 subagents max | 4G (systemd limit) | Monitoring is lightweight |
| Other (user sessions, companion) | Remaining | Remaining | Must leave 1G+ free |

### Scheduling De-conflict

All heavy tasks are scheduled at different times to avoid overlap:

| Time (CAT) | Task | Platform | Weight |
|---|---|---|---|
| 01:00 Mon | Repo inventory sync | Hermes | Light |
| 02:00 Sun | CLAUDE.md coverage scan | NanoClaw | Heavy |
| 03:00 Daily | Dependency vuln scan | Hermes | Light |
| 04:00 Mon | Shared CI validation | NanoClaw | Heavy |
| 06:00 Daily | Code Healer runs | NanoClaw | Heavy |
| 08:00 Daily | Morning briefing | Hermes | Light |
| 16:00 Fri | Weekly digest | Hermes | Light |
| */15 min | CI status poll | Hermes | Very light (API calls only) |
| */30 min | Fix request poll | NanoClaw | Light (only heavy if fixes needed) |

### Memory Safety

- Hermes uses remote model inference (Nous Portal / OpenRouter) — no local GPU/model memory
- NanoClaw spawns Claude Code CLI per container — heavier, but one-at-a-time
- resource-monitor.sh (existing cron) catches memory pressure — add Hermes process to its watchlist
- If memory drops below 1G, both platforms should defer non-critical tasks

## Implementation Phases

### Phase 1: Foundation (Week 1)

**Files/systems to create:**

1. **GitHub repo: `rc-international/repo-health`**
   - Issue templates for auto-fix requests
   - Labels: `auto-fix`, `ci-failure`, `dependency`, `claude-md`, `vulnerability`
   - README documenting the alerting pipeline

2. **NanoClaw group: `repo-health-fixer`**
   - Register group via MCP
   - Write CLAUDE.md with fix conventions
   - Schedule the poll-fix-requests task (every 30 min)

3. **Hermes deployment**
   - Create `hermes-agent.service` systemd unit
   - Configure Docker execution mode
   - Connect to Nous Portal for model inference
   - Configure Discord messaging
   - Set up the 15-minute CI status poll

4. **Fix the 4 known CI failures manually** (don't wait for automation)
   - nanoclaw: renew app token
   - fcast: fix lint config blocking tests
   - admagic: update Python version or fix dep install
   - recce: fix Playwright daily sanity

**Acceptance criteria:**
- [ ] Hermes successfully polls CI status and posts to Discord
- [ ] NanoClaw `repo-health-fixer` group responds to fix requests
- [ ] repo-health GitHub repo exists with issue templates
- [ ] 4 known CI failures have fix PRs open

### Phase 2: Monitoring and Alerting (Week 2)

**Systems to create:**

1. **Hermes CI failure tracker** with state transitions
2. **Hermes daily morning briefing** (08:00 CAT)
3. **wilco-notify integration** for Hermes escalations
4. **NanoClaw `code-healer` group** with daily scheduled heals

**Acceptance criteria:**
- [ ] Daily briefing posts to Discord by 08:05 CAT
- [ ] CI failure -> fix request -> PR pipeline works end-to-end
- [ ] wilco-notify fires on 48h SLA breach

### Phase 3: Coverage Expansion (Week 3)

**Systems to create:**

1. **NanoClaw `claude-md-generator` group** with weekly scan
2. **Hermes dependency vulnerability scanner** (daily)
3. **Hermes weekly digest** (Friday 16:00 CAT)
4. **NanoClaw shared CI validation** (Monday 04:00 CAT)

**Acceptance criteria:**
- [ ] CLAUDE.md PRs generated for repos missing them
- [ ] Dependency vulnerabilities detected and reported
- [ ] Weekly digest sent with accurate SLA metrics
- [ ] Shared CI repo has basic test coverage

### Phase 4: Maturity (Week 4+)

1. **NanoClaw dependency update PRs** — triggered by Hermes vulnerability alerts
2. **Hermes SLA dashboard** — persistent tracking of time-to-fix metrics
3. **Test scaffolding** for the ~8 repos with no CI
4. **Auto-scaling** — NanoClaw defers tasks when VPS memory is low
5. **Feedback loop** — Hermes learns which fix types NanoClaw succeeds at vs needs human review

## Testing Strategy

1. **Phase 1 smoke test:** Manually create a GitHub issue in repo-health with `auto-fix` label. Verify NanoClaw picks it up within 30 minutes.
2. **Phase 1 smoke test:** Break CI on a test repo. Verify Hermes detects within 15 minutes and alerts Discord.
3. **Integration test:** Break CI -> Hermes detects -> creates issue -> NanoClaw picks up -> creates fix PR. End-to-end within 1 hour.
4. **Resource test:** Run both platforms simultaneously during heavy tasks. Monitor with `resource-monitor.sh`. Verify no swap exhaustion.
5. **Escalation test:** Let a CI failure sit for 48h. Verify wilco-notify escalation fires.

## Risks (Pre-Mortem)

### Tigers:

- **Hermes model quality for GitHub API parsing** (MEDIUM)
  - Hermes uses non-Claude models. GitHub API response parsing may be less reliable.
  - Mitigation: Use structured tool calls, not free-form parsing. Write explicit Hermes skills for API interaction patterns. Test thoroughly in phase 1.

- **VPS resource contention during overlapping heavy tasks** (HIGH)
  - NanoClaw Code Healer + Hermes subagents could coincide despite scheduling
  - Mitigation: Stagger schedules as shown above. Add memory check before NanoClaw container spawn. Hermes defers if memory <2G.

- **GitHub API rate limits** (MEDIUM)
  - 57 repos polled every 15 min = 228 API calls/hour minimum
  - Mitigation: Use conditional requests (If-Modified-Since), batch with GraphQL API, cache results in Hermes persistent memory.

- **NanoClaw fix quality** (MEDIUM)
  - Auto-generated fix PRs may introduce bugs or not address root cause
  - Mitigation: All fix PRs require human review. Never auto-merge. Track fix acceptance rate.

### Elephants:

- **Hermes is untested** (HIGH)
  - User hasn't used Hermes yet. Actual capabilities may differ from documentation.
  - Note: Phase 1 is deliberately light on Hermes responsibilities. Expand only after confirming it works reliably. Have a fallback plan where NanoClaw handles monitoring via scheduled prompts if Hermes underperforms.

- **57 repos is a lot of context** (MEDIUM)
  - Neither platform may handle 57-repo-wide operations gracefully in a single session
  - Note: Batch repos into groups of 10-15. Process sequentially. Track progress in persistent state.

## Out of Scope

- Auto-merging fix PRs (always require human review)
- Local model inference for Hermes (use cloud APIs to save VPS RAM)
- NanoClaw WhatsApp/Telegram skills (use Discord as primary channel)
- Monitoring non-RC-International repos
- Performance benchmarking or load testing of the repos themselves

## Estimated Complexity

- Phase 1: Medium (1 week, mostly configuration and setup)
- Phase 2: Medium (1 week, integration work)
- Phase 3: Low-Medium (1 week, extending established patterns)
- Phase 4: Ongoing (incremental improvements)

Total: 3 weeks to functional system, then ongoing refinement.
