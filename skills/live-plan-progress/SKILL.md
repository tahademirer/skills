---
name: live-plan-progress
description: Use when about to execute a checkbox implementation plan (a writing-plans style `### Task N:` / `- [ ]` markdown file) and the user wants to watch progress live, asks for a progress/status page, tracker or dashboard for the work, or says "show me how it's going as you implement". Also use when resuming such a plan whose header already has a `Live progress:` link.
---

# Live Plan Progress

## Overview

Publish the plan as a claude.ai artifact (a status board), then update it at every checkpoint while you implement, so the user watches tasks move To do → In progress → Done without asking.

**Core principle:** the plan file is the source of truth (ticked boxes, blocker lines); the artifact mirrors it. Every update is one small `edit_version` that flips status tokens. Never re-send the whole page for a status change.

Needs the `claude-artifacts` MCP tools (`guide`, `publish_files`, `edit_version`, `get_artifact`, `read_artifact`). Without them, say so and stop; don't fake a page.

Scripts live in this skill's `scripts/` directory; run them with `python3 <skill-dir>/scripts/<name>.py`.

## Setup (once per plan)

1. **Plan header has `> **Live progress:**`?** You are resuming: go to "Resume".
2. **Artifact server:** call `guide` with `intent: "other"`, and `guide` with `topic: "pages"` if you haven't this session (the server requires both before a first publish). The intent answer suggests ready-made types such as Dashboard: **ignore that suggestion**; this skill ships its own page.
3. **Build:** `python3 scripts/build_page.py <plan.md> <scratch-dir>`. It prints the title to publish with. Read the generated `index.html` before publishing it.
4. **Publish:** `publish_files` with `files: [{as: "index.html", path: <absolute path>}]`, `title:` the printed title (`<plan title> · progress`), `icon: "checklist"`. Keep `slug`, `version` and `read` from the result.
5. **Link it:** `python3 scripts/plan_state.py link <plan.md> <url> <slug>` (writes the `Live progress` line under the H1), and give the user the url.

## The page's data

The page renders from a JSON block, **one record per line**, so every status has a unique anchor:

```text
"state":"running",                                  ← running | blocked | finished
{"id":"T2","s":"todo","title":"HTTP middleware"},     ← task: todo | doing | done | blocked | skipped
{"id":"T2.1","s":"todo","text":"Step 1: ..."},         ← step: todo | done | blocked | skipped
"log":[                                             ← append point (occurs exactly once)
{"at":"2026-12-09T21:46:39+03:00","kind":"start","msg":"..."}
```

Percent, counts, "updated N min ago", the segmented track and which task panel is open are computed by the page. You only change status tokens and add log lines.

## Checkpoints

Send an update at exactly these moments:

| Moment | Plan file (first) | Artifact edits |
|--------|-------------------|----------------|
| Task starts | nothing | task `todo`→`doing` + log `start` |
| Steps finish (at the latest when their commit lands) | `plan_state.py tick` them | those steps `todo`→`done` + log `done` (with the sha if committed) |
| Task finishes, next one starts | tick remaining steps | remaining steps →`done`, task →`done`, next task `todo`→`doing`, one log `done` line naming both |
| Blocked | `plan_state.py block <plan> T3.2 "reason"` | step →`blocked`, task →`blocked`, `"state":"running"`→`"state":"blocked"` + log `blocked`: the reason and what you need |
| Unblocked | `plan_state.py unblock <plan> T3` | step →`todo`, task →`doing`, state →`running` + log `note` |
| All tasks done | tick | last statuses, `"state":"running"`→`"state":"finished"` + log `finish` |

Moments that coincide (the commit that finishes a task, steps that finished before a blocker) are one checkpoint: one call, one log line. A task with a blocked step is `blocked` even if other steps are done. Log lines are inserted at the top, so the page shows newest first.

When blocked, tell the user in chat what you need, then wait; the page already shows it.

## One checkpoint = ONE `edit_version` call

1. Change the plan file first (table above). `python3 scripts/plan_state.py tick <plan> T1.3` ticks by id, so near-identical step lines ("Step 3: Commit") can't be confused.
2. Time: `date +%Y-%m-%dT%H:%M:%S%z | sed -E 's/([0-9]{2})$/:\1/'` (you have no clock; never invent one).
3. All of the checkpoint's changes in **one** call, log line last:

```json
{
  "slug": "<slug>",
  "base_version": "<version from the LAST publish/edit result>",
  "edits": [
    {"old_text": "\"id\":\"T1.3\",\"s\":\"todo\"", "new_text": "\"id\":\"T1.3\",\"s\":\"done\""},
    {"old_text": "\"id\":\"T1\",\"s\":\"doing\"",  "new_text": "\"id\":\"T1\",\"s\":\"done\""},
    {"old_text": "\"id\":\"T2\",\"s\":\"todo\"",   "new_text": "\"id\":\"T2\",\"s\":\"doing\""},
    {"old_text": "\"log\":[", "new_text": "\"log\":[\n{\"at\":\"2026-12-09T22:10:05+03:00\",\"kind\":\"done\",\"msg\":\"T1 done (commit 3f9c2ab). Starting T2.\"},"}
  ]
}
```

4. Keep the result's `version`: it is the next `base_version`.

Log `kind`: `start`, `done`, `note`, `blocked`, `review`, `finish`. `msg` is one plain sentence (what finished, commit sha, test result, what's next) and is a JSON string: a quote is written `\"`, a backslash `\\`, and a less-than sign as the six characters `<`.

## Rules that keep edits applying

| Rule | Why |
|------|-----|
| `old_text` includes the **current** status (`"id":"T2","s":"todo"`) | Unique anchor; a wrong belief fails with "not found" and publishes nothing |
| Keep the closing quote of the id (`"id":"T1",`) | `"id":"T1` alone also matches T1.1 and T10 |
| `base_version` = `version` of your last result or of `get_artifact`, never a remembered one, never the `…#part` id of a partial `read_artifact` | Stale version → 409 conflict |
| On conflict (409): `get_artifact` for the live version, `read_artifact` to see current tokens, redo the edits against them, retry | Never resend old content with the new version |
| Artifact shared (`read` is `users`/`org`/`public` in the last result or `get_artifact`): pass `shared_live` with that value on every edit | Once the user shares the page, edits without it are rejected |
| Never edit `<title>` or the `claude:search` meta | They hold no status, so status edits never make them untrue |
| Subagent-driven execution: **only the controller** edits the artifact and the plan | Parallel writers conflict on `base_version` |

## Resume (after compaction or a new session)

1. Slug from the plan header's `Live progress` line.
2. `get_artifact(slug)` → live `version` and `read`.
3. `python3 scripts/plan_state.py show <plan>` (what the page should show) vs. `read_artifact` (what it shows). Drift → fix it in one `edit_version` (the plan wins, blocked included), with a `note` log line "Resumed; synced with plan".

## Rebuild (only when the plan's task list itself changed)

Save the live page (`read_artifact`, all parts) to a file, then `python3 scripts/build_page.py <plan> <dir> --log-from <saved page>`: statuses come from the plan, the log is carried over. Republish with `publish_files` plus `slug` and `base_version`. Any local `index.html` from before is stale after edits; never publish it.

## Common mistakes

- **Updating only at the end.** The user should see `doing` the moment a task starts.
- **`publish_version` for a status change.** Costly, and a rebuild without `--log-from` wipes the log.
- **Several `edit_version` calls for one checkpoint.** Each is a version; batch them.
- **Artifact and plan disagree** because one was changed and not the other.
- **Status in the title or the search meta.**
