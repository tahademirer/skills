---
name: parallel-plan-execution
description: Use when executing a checkbox implementation plan (`### Task N:` sections, possibly grouped under `## Phase` headings) with subagents and several tasks or phases look independent, or when the user asks to run plan tasks in parallel, "as fast as possible", or with multiple agents at once.
---

# Parallel Plan Execution

## Overview

Run a plan's independent tasks at the same time: group them into **waves** (tasks in one wave share no files and don't need each other's output), give each implementer its **own git worktree and runtime resources**, review each task, and merge into one integration branch, wave by wave.

**REQUIRED BACKGROUND:** superpowers:subagent-driven-development (SDD). Everything there still applies: implementer and reviewer templates, task brief, review package, fix loop, ledger, final review, model selection. This skill replaces exactly one SDD rule, "never dispatch multiple implementation subagents in parallel", with the protocol below. Nothing else is relaxed.

**Core principle:** parallelism buys wall-clock time; it never buys skipping a gate. Every task still gets its own review, and every wave ends green before the next starts.

## 1. Analyse the plan into waves

```bash
python3 <skill-dir>/scripts/wave_plan.py <plan.md> [--dep T2:T1 ...] [--max-parallel 3]
```

It reads each task's `Files:` (Create/Modify/Test), `Interfaces:` (Produces/Consumes, including `Consumes: Task 1 ...`) and `**Depends on:**`, and prints a wave table with the reason each task waits. Rules it applies: a consumer runs in a later wave than its producer; two tasks touching the same file (or the lockfile of the same manifest, or the same numbered file prefix like `0042_*` in one directory) never share a wave; a task without a `Files:` block runs alone. Phases are labels only: tasks of different phases run together unless the plan says `**Depends on:** Phase A`.

Then **read every task's text** for dependencies the plan didn't declare, and add each with `--dep LATER:EARLIER`, rerunning until the table is right:

| Hidden dependency | Example |
|-------------------|---------|
| Data/schema | "tests against the migrated table" → depends on the migration task |
| Generated code | needs `sqlc generate` / protobuf output another task produces |
| Shared registries | route tables, DI wiring, i18n files, feature-flag lists not listed in Files |
| Config/env | a new env var or config field another task introduces |
| Fixtures/seed data | tests that read rows another task inserts |

`--dep` is for real data or compile dependencies only. Same-file conflicts need none (the script already keeps them apart), and a dependency you only suspect (a UI test that mocks the API) is not one: over-declaring serializes the plan.

Fix plan defects **before** dispatch: edit the plan file (renumber colliding migrations, add missing `Files:` lines), write the ruling in the ledger, and **rerun the script**, since a fix can move tasks to an earlier wave. Then record the final table in the ledger:

```
Wave plan: W1 T1,T5 | W2 T2,T4,T6 | W3 T3,T7  (--dep T2:T1; T4 migration renumbered 0043)
```

## 2. Isolate runtime resources

Separate worktrees isolate files, not processes. List what tests touch at runtime and give each parallel implementer its own copy:

| Resource | Isolation |
|----------|-----------|
| Test database | own database per task (e.g. `TEST_DATABASE_URL=.../app_test_t4`), created before dispatch from the integration HEAD's schema (`CREATE DATABASE app_test_t4 TEMPLATE app_test_base`, or run the migrations into it); the wave gate uses its own database too |
| Ports | own port range per task (`PORT=18080 + 10×n`) |
| Containers, queues, buckets | own name prefix per task |
| Caches, build output outside the worktree | per-task directory |

If a resource can't be isolated, the tasks using it go in different waves (`--dep`). Record which in the ledger.

## 3. Run a wave

0. Once per plan: an integration branch `feat/<plan-name>` (superpowers:using-git-worktrees sets up its workspace), and `.worktrees/` in `.gitignore`.
1. `WAVE_BASE=$(git rev-parse HEAD)` on the integration branch (never `main`). Ledger: `Wave N: dispatched T1,T5 base <sha7>`.
2. One worktree per task, from the controller, then install its dependencies there (a fresh worktree has no `node_modules`, no build cache):
   `git worktree add -b wave<N>/T<k> <repo>/.worktrees/T<k> $WAVE_BASE` then e.g. `npm ci` / `go mod download` inside it
3. Dispatch **all** implementers of the wave in **one message** (that is what makes them run in parallel), each from SDD's implementer template plus this block:
   ```
   Workspace: work only in <worktree path>, on branch wave<N>/T<k>. Do not merge, rebase or switch branches.
   Your files: <the task's footprint from wave_plan>. If you need to change any other file, stop and report NEEDS_CONTEXT naming it.
   Runtime: <the task's isolated resources, as env vars>.
   Other tasks run at the same time in other worktrees; never touch anything outside yours.
   ```
4. As each implementer reports DONE: review package for `$WAVE_BASE..wave<N>/T<k>` (run it inside that worktree), task review, fix loop by resuming the same implementer in the same worktree. Reviews of different tasks may run in parallel too.
5. Review clean → merge, one at a time, in plan order among the finished ones:
   `git merge --no-ff wave<N>/T<k>`, then that task's build and tests on the integration branch. Ledger: `Task T<k>: merged <sha7>, review clean`.
6. **Merge conflict or red after merge** means the footprint or a dependency was wrong. `git merge --abort` (or revert the merge), resume that task's implementer: rebase its branch onto the integration HEAD in its worktree, resolve, re-test; then a scoped re-review; then merge again. Record the missed dependency in the ledger.
7. **Wave gate:** all tasks merged → full build + full test suite on the integration branch. Red → superpowers:systematic-debugging, fix through a dispatched fixer, re-run. Never start the next wave on red. Ledger: `Wave N: green <sha7>`.
8. Remove the wave's worktrees and branches (`git worktree remove`, `git branch -d`), then the next wave from the new HEAD.

After the last wave: SDD's final whole-branch review, then superpowers:finishing-a-development-branch.

## Live board

With live-plan-progress, build the board with `--lanes <wave_plan --json output>` so each wave is a lane, and write every task's `running → review → fix → done` there. Only the controller writes to the board and the plan.

## Red flags: stop and correct

| Thought | Reality |
|---------|---------|
| "I'll write the interface stub myself first, then dispatch" | The controller never implements. A contract-first stub is a plan task with its own review; add it as a wave of its own. |
| "This task can just apply the other task's SQL itself" | That's an undeclared dependency. `--dep`, don't work around it. |
| "We're in a hurry, skip the per-task reviews" | The reviews are the gate; run them in parallel instead. Speed comes from waves, not from dropping checks. |
| "Small semantic conflict, I'll fix it on the integration branch" | Resume the task's implementer; controller fixes skip review and pollute your context. |
| "They share the test DB, it'll probably be fine" | Parallel migrations and fixtures on one DB give flaky, misleading failures. Isolate or serialize. |
| "Start wave 2 while wave 1 is still merging" | Wave 2 branches from wave 1's merged, green HEAD or it builds on a guess. |
| "More agents = faster, dispatch all 7" | Past `--max-parallel` (default 3, never above 5) merge and review queues dominate, and conflicts multiply. |

## Ledger lines (survive compaction)

```
Wave plan: W1 T1,T5 | W2 T2,T4,T6 | W3 T3,T7   (rulings: ...)
Isolation: T2 db app_test_t2, T4 db app_test_t4
Wave 1: dispatched T1,T5 base 1a2b3c4
Task T1: merged 3f9c2ab, review clean
Wave 1: green 8d41e02
```

On resume, trust the ledger and `git log` / `git worktree list` over memory: a task whose branch is merged is done; a worktree with commits but no merge line is mid-review.
