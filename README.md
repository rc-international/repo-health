# repo-health

Repo health monitoring hub for RC International. This repo serves as the handoff interface between **Hermes** (monitoring/detection) and **NanoClaw** (automated fixes).

## How It Works

```
Hermes detects failure → creates issue here → NanoClaw picks up → creates fix PR
```

### Detection (Hermes — own box)

- **CI status poll** every 15 min across all active repos
- **Dependency vulnerability scan** daily at 03:00 CAT
- **Daily briefing** at 08:00 CAT → Discord `#repo-health-daily`
- **Weekly digest** Friday 16:00 CAT → Discord + Email
- **SLA tracking** — escalates via `wilco-notify` if CI failure exceeds 48h

### Remediation (NanoClaw — VPS)

- **repo-health-fixer** group polls this repo every 30 min for `auto-fix` issues
- **code-healer** group runs daily at 06:00 CAT against repos with active CI failures
- **claude-md-generator** group runs weekly to ensure all repos have CLAUDE.md

### Alert Levels

| Condition | Channel | wilco-notify |
|-----------|---------|-------------|
| CI failure detected | Discord `#repo-health-alerts` | `--level warning` |
| CI failure >48h | Discord + Email | `--level error --title "CI SLA breach"` |
| Critical dependency vuln | Discord + Email | `--level error --title "CVE: {id}"` |
| Fix PR created | Discord `#repo-health-fixes` | — |
| Fix PR merged, CI green | Discord `#repo-health-alerts` | — |

## Labels

| Label | Color | Purpose |
|-------|-------|---------|
| `auto-fix` | `#0E8A16` | NanoClaw should attempt automated fix |
| `ci-failure` | `#D93F0B` | CI workflow failure |
| `dependency` | `#FBCA04` | Dependency update or vulnerability |
| `claude-md` | `#1D76DB` | Missing or stale CLAUDE.md |
| `vulnerability` | `#B60205` | Security vulnerability |
| `escalated` | `#E4E669` | Exceeded 48h SLA, needs human attention |

## Active Repos (17)

wilco, datarake, darena, companion, leadminer, nanoclaw, fcast, admagic, recce, dtest, dops, Forkast, valors-vps, bizbusqueda, sandman, threadranger, parqinglot

## Hermes Setup (separate box)

Hermes runs on its own box, not the NanoClaw VPS.

### Requirements

- Docker
- Cerebras API key (optimized for GLM inference)
- Discord bot token (same bot or separate)
- Email SMTP credentials for escalations
- GitHub token with read access to rc-international org

### Configuration

1. Clone Hermes Agent from nousresearch
2. Configure messaging: Discord (primary) + Email (escalations)
3. Configure model backend: Cerebras (GLM-optimized inference)
4. Set up scheduled tasks:
   - CI poll: every 15 min
   - Dep vuln scan: daily 03:00 CAT
   - Morning briefing: daily 08:00 CAT
   - Weekly digest: Friday 16:00 CAT
   - Repo inventory: Monday 01:00 CAT
5. On failure detection: create issue in this repo with `auto-fix` + relevant label
6. On 48h SLA breach: call `wilco-notify --level error` and send email
