---
name: CI Failure
about: Automated report of a CI workflow failure
title: "CI failure: REPO_NAME — WORKFLOW_NAME"
labels: auto-fix, ci-failure
assignees: ''
---

## Repo

`rc-international/REPO_NAME`

## Workflow

WORKFLOW_NAME

## Failure Details

**Run URL:** LINK_TO_FAILED_RUN
**Failed step:** STEP_NAME
**First failed:** TIMESTAMP
**Consecutive failures:** COUNT

## Error Summary

```
PASTE_ERROR_LOG_EXCERPT
```

## Suggested Fix Category

- [ ] Expired token/secret
- [ ] Dependency install failure
- [ ] Lint/format error
- [ ] Test failure
- [ ] Build error
- [ ] Version mismatch
- [ ] Missing env/secret
- [ ] E2E/Playwright failure
- [ ] Other

---
*Created by Hermes CI Monitor*
