---
name: bug-hunting
description: Use when the user asks to scan, audit, sweep or review a whole app or monorepo for bugs, potential bugs, risks, race conditions or security holes ("tara", "genel bir bak", "what's broken", "find bugs before launch", "health check the codebase") rather than reviewing one diff or fixing one known bug.
---

# Bug Hunting

## Overview

A read-only sweep of a whole codebase that ends in a published claude.ai report page: the conclusion first, a unit × severity triage matrix, a fix order, and a card per finding (palette and type of plan-runner's live-plan-progress).

**Core principle:** a finding counts only if it points at a line and a concrete failure. Subagents report plausible bugs with the same confidence as real ones, so you open the cited line of every critical finding yourself before it goes in the report.

For one diff use a code-review skill; for one known bug use systematic-debugging. For feature ideas use `potential-discovery` (same plugin); run both in one session if asked, sharing step 1.

Publishing needs the `claude-artifacts` MCP tools (`guide`, `publish_files`). Without them, write `index.html` to the scratchpad, say it was not published, and give its path.

## Process

1. **Ground rules.** Read-only: no edits, commits, branches or stashes; the user's uncommitted work stays as it is. No test suites that write to a shared dev database, Redis or queue (watch for `FlushDB`, `TRUNCATE`, fixtures against the dev DB); unit tests and static checks only.
2. **Collect what is already known**, so it is listed once under "known", never re-reported as new:
   - findings ledgers, inspection/audit docs, `RESOLVED`/`KNOWN_ISSUES` files
   - open plans and specs (`docs/**/plans`, `docs/**/specs`), TODO trackers the repo links
   - project memory and CLAUDE.md notes about deferred or tracked issues
3. **Map units** from the repo map (CLAUDE.md, workspace files, top-level dirs): each deployable app or shared package is a unit. Units being replaced (old app before cutover) get a glance, not a full audit; say so in `checked`.
4. **Run cheap static checks yourself**, in parallel with step 5: type checkers, `go vet`, linters, unit tests with `-race` where they need no services. Failures are findings.
5. **Fan out one `general-purpose` agent per unit (or pair of small units), all in one message.** Not `Explore`: it locates code, it does not audit it. Each brief follows the template below. 3 to 5 agents.
6. **Verify.** For every critical (and every medium you'd put in the fix order) open the cited lines yourself. Confirmed → `verified: true`. Not reproducible from the code → downgrade, mark `verified: false`, or drop. Never cite a line you have not seen.
7. **Write `findings.json`** in the scratchpad (schema in `scripts/build_report.py`; example in `examples/findings.json`), in the user's language (`lang`). Ids `B1…` in severity order; `short` is a 2–4 word label for the matrix pill; `summary` states the conclusion and the first thing to fix.
8. **Build and publish:**
   - `python3 <skill-dir>/scripts/build_report.py findings.json <scratch>/bugs` (it lists every schema problem; fix and rerun)
   - `guide` with `intent: "other"`, then `topic: "pages"`, if not yet read this session (the server requires it; ignore suggested types: this skill ships its own page)
   - `publish_files` with `files: [{as: "index.html", path: <absolute>}]`, the printed title, `icon: "bug"`
9. **Reply** with the link, the counts, and the 3–5 findings to fix first, one line each. The page holds the detail.

## Agent brief template

```
READ-ONLY audit of <unit> in <repo path>. Do not edit, commit, branch, or run tests that touch a shared DB/Redis/queue.
Orientation: read <unit CLAUDE.md / README / architecture doc> first.
Already known, do NOT report: <list from step 2>.
Hunt for, in this unit: <5-8 concrete lenses picked from the table below, named in this codebase's terms>.
Output: findings, each with severity (critical/medium/low), exact file:line, one-sentence defect,
a concrete failure scenario (inputs/state → wrong result), suggested fix, confidence. Only code you read.
Then a "checked, fine" list. Under ~900 words.
```

## Lenses (pick per unit)

| Area | Ask |
|------|-----|
| Write paths | What if step 2 fails after step 1 committed? Retries duplicate? Idempotency? |
| Authz | Every gate enforced on every path (write, read, realtime), or only one? IDOR? Bans/blocks both directions? |
| State machines | Who moves status, on clock or on real signal? Postponed, cancelled, overtime, out-of-order events? |
| External APIs | Quota, 429, partial failure, unbounded `Retry-After`, malformed body, alerting when it stops |
| Jobs / cron | Panic recovery, overlap, single-replica assumptions, unbounded fan-out |
| Realtime | Reconnect + backfill, close codes the client won't retry, presence drift, multi-device |
| Client session | Logout revokes server tokens and push tokens, refresh races, per-user stores reset |
| Payments | Webhook auth, idempotency, ownership transfer, sandbox in prod, product change |
| Contracts | Shared constants/error codes/event names drifting between units; emitted but never handled |
| Input | Unvalidated ids/enums → 500 instead of 400, case-sensitive emails, unbounded lists |

## Severity

| Level | Means |
|-------|-------|
| `critical` | Users lose data, money, security or the core feature in a normal scenario; or a store-review/compliance hole |
| `medium` | Wrong behaviour in a realistic edge case, or a reliability gap that bites under load or outage |
| `low` | Risk, hygiene or latent bug with no current trigger |

## Common mistakes

- **Pasting subagent findings unverified.** Their confidence is not evidence. Step 6 is the job.
- **Re-reporting known issues as new.** Step 2 first; known items go in `known`, one line each.
- **Running the integration suite** and wiping the user's dev data, or failing on a shared dev DB and calling it a bug.
- **A wall of text in chat.** The page is the deliverable; chat gets the link and the top few.
- **Explore agents for auditing.** They return locations, not defects.
- **Publishing without the user's language.** `lang` follows the conversation.
