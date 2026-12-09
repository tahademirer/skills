---
name: live-plan-progress
description: Use when about to execute a checkbox implementation plan (a writing-plans style `### Task N:` / `- [ ]` markdown file) and the user wants to watch progress live, asks for a progress/status page, tracker, board or dashboard for the work, or says "show me how it's going as you implement". Also use when resuming such a plan whose header already has a `Live progress:` link.
---

# Live Plan Progress

## Overview

Publish the plan as a claude.ai artifact, a live board: each lane (phase or parallel wave) is a line, each task a station coloured by its status (grey waiting, crimson running, amber review/fix, green done, red blocked), with one progress bar and percentage on top and recent activity below. The page is static; its data lives in the **artifact database**, and the page subscribes to it, so every write you make appears on the user's screen instantly, with no republish.

**Core principle:** the plan file is the source of truth (ticked boxes, blocker lines); the database mirrors it. Every update is one small `db_write`: a `merge` into `board/state` plus a new `log/…` document.

Needs the `claude-artifacts` MCP tools: `guide`, `publish_files`, `declare_capabilities`, `db_write`, `db_get`. Without them, say so and stop; don't fake a page.

Scripts are in this skill's base directory: run `python3 <skill-dir>/scripts/<name>.py`.

## Setup (once per plan)

1. **Plan header has `> **Live progress:**`?** You are resuming: go to "Resume".
2. **Artifact server:** `guide` with `intent: "other"`, and `guide` with `topic: "pages"` if not yet read this session (the server asks for both before a first publish). The intent answer suggests ready-made types such as Dashboard: **ignore that**; this skill ships its own page.
3. **Build:** `python3 scripts/build_page.py <plan.md> <scratch-dir>` → `index.html`, `seed.json`, `seed-ops.json`. Lanes default to the plan's `## Phase` headings (one lane "Plan" when there are none); when running waves (parallel-plan-execution), pass `--lanes <wave_plan --json output>` to get one lane per wave. Read both files before publishing.
4. **Publish** `publish_files` with `files: [{as: "index.html", path: <absolute path>}]`, the title the script printed, `icon: "checklist"`.
5. **Declare the database** (new page: publish first, then declare): `declare_capabilities` with `base_version` = the publish result's version and
   `capabilities: {"db": {"rules": [{"path": "board", "read": "view", "write": "admin"}, {"path": "log", "read": "view", "write": "admin"}]}, "user": {}}`.
6. **Seed:** one `db_write` whose `ops` is the content of `seed-ops.json`, verbatim (it sets `board/state` and the first log entry). Keep the returned `version` of `board/state` (it starts at 1).
7. **Link:** `python3 scripts/plan_state.py link <plan.md> <url> <slug>`, and give the user the url. Mention once that the page shows live data only to people signed in to Claude.

## The data

`board/state` (one document):

```json
{"title": "...", "goal": "...", "source": "docs/plans/x.md", "state": "running",
 "lanes": [{"id": "W1", "name": "Wave 1", "note": "2 in parallel"}],
 "tasks": {"T1": {"n": "1", "title": "...", "lane": "W1", "s": "todo", "note": "optional one line",
                  "steps": {"1": {"t": "Step 1: ...", "s": "todo"}}}}}
```

- `state`: `running` | `blocked` | `finished` | `paused`
- task `s`: `todo` | `running` | `review` | `fix` | `done` | `blocked` | `skipped` (`review`/`fix` are the reviewer and fix-loop phases of subagent-driven development)
- step `s`: `todo` | `done` | `blocked` | `skipped`
- `note`: one short line shown under the station (what is happening, what is blocking). Remove it with `{"__delete__": true}`.
- Optional `plans`: `[{"title": "Plan 2: API", "status": "todo|writing|ready|running|done|blocked", "note": "..."}]` for a series of plans; the page shows a Plans panel only when it is present.
- Optional `updatedAt`; without it the page uses the newest log entry's time.

`log/<id>` (one document per event, never edited): `{"at": "<time>", "kind": "start|done|review|fix|note|blocked|finish", "task": "T3", "msg": "one plain sentence"}`; leave `task` out for plan-wide events. Id: the time as `YYYYMMDDTHHMMSS` plus `-<task or word>`, e.g. `log/20261209T221005-T3`. The page shows the newest 60.

The page computes the percentage, counts and per-lane progress itself.

## Checkpoints

| Moment | Plan file (first) | `board/state` merge |
|--------|-------------------|---------------------|
| Task starts (implementer dispatched) | nothing | task `s: "running"` |
| Implementer done, review starts | tick its steps (`plan_state.py tick`) | steps `done`, task `s: "review"` |
| Review found issues, fix round | nothing | task `s: "fix"`, `note`: what is being fixed |
| Task complete | ticked | task `s: "done"`, note deleted |
| Blocked | `plan_state.py block <plan> T3.2 "reason"` | step + task `blocked`, `note`: the reason; `state: "blocked"` only if nothing else can proceed |
| Unblocked | `plan_state.py unblock <plan> T3` | step `todo`, task `running`, note deleted, `state: "running"` |
| Plan finished | all ticked | `state: "finished"` |

Every checkpoint also writes one `log/…` document. Inline execution with no review: use `running` → `done`. Moments that coincide (a commit that finishes a task, a task done and the next started) are one checkpoint: one call, one log line. When blocked, tell the user in chat what you need; the board already shows it.

## One checkpoint = ONE `db_write`

1. Change the plan file first (table above). `plan_state.py tick <plan> T1.3` ticks by id, so near-identical step lines can't be confused.
2. Time: `date +%Y-%m-%dT%H:%M:%S%z | sed -E 's/([0-9]{2})$/:\1/'` (you have no clock; never invent one). Run it in the same Bash call as the `tick`.
3. One call, `merge` with `ifVersion` + the new log document:

```json
{"slug": "<slug>", "ops": [
  {"op": "merge", "path": "board/state", "ifVersion": 7,
   "data": {"tasks": {"T1": {"s": "done", "note": {"__delete__": true}},
                      "T2": {"s": "running", "steps": {"1": {"s": "done"}}}}}},
  {"op": "set", "path": "log/20261209T221005-T1",
   "data": {"at": "2026-12-09T22:10:05+03:00", "kind": "done", "task": "T1", "msg": "Merged (commit 3f9c2ab), review clean. T2 started."}}
]}
```

`merge` is deep: send only the fields that change. Keep the result's version of `board/state` for the next `ifVersion`. Send one `db_write` at a time (rate limit).

## Rules that keep writes applying

| Rule | Why |
|------|-----|
| `ifVersion` = the `board/state` version from your last write or `db_get` | A stale version refuses the whole call; nothing is written |
| Refused for version: `db_get board/state`, redo the change on what it holds, resend | Never resend a blind `set` over it; that wipes others' changes |
| Status changes are `merge`, never `set` on `board/state` | `set` replaces the whole document |
| Log documents are new ids, never edited | No version to track, no document size cap |
| Artifact shared publicly (`read: "public"`): pass `shared_live: "public"` on every `db_write` | Otherwise the write is refused |
| Subagent-driven or parallel execution: **only the controller** writes to the board and the plan | Parallel writers race on `ifVersion` |
| The plan's task list changed (task added/removed) | Rebuild with `build_page.py`, then `merge` only the new tasks/lanes; the page itself needs no republish |

## Resume (after compaction or a new session)

1. Slug from the plan header's `Live progress` line.
2. `db_get board/state` → live data and version.
3. Compare with `python3 scripts/plan_state.py show <plan>` (the plan's truth). Drift → one `merge` fixing it (the plan wins, blocked included) with a `note` log line "Resumed; synced with plan".

## Common mistakes

- **Updating only at the end.** The user should see `running` the moment a task starts.
- **Republishing the page to change a status.** The page never changes during a run; only the database does.
- **Several `db_write` calls for one checkpoint.** Batch the merge and the log line.
- **Board and plan disagree** because one was changed and not the other.
- **Seeding before declaring the database**: `db_write` is refused until the page declares `db`.
