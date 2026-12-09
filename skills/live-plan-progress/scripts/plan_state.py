#!/usr/bin/env python3
"""Read and change a checkbox implementation plan's state.

    python3 plan_state.py show    PLAN.md               # JSON: state, tasks, steps (what the page should show)
    python3 plan_state.py tick    PLAN.md T2.3 [T2.4..]  # tick steps
    python3 plan_state.py block   PLAN.md T3.2 "reason"  # record a blocker in the plan
    python3 plan_state.py unblock PLAN.md T3             # remove the blocker line(s) of a task
    python3 plan_state.py link    PLAN.md URL SLUG       # write/replace the Live progress line under the H1

Step ids are T<task>.<n>, n counting the task's top-level `- [ ]`/`- [x]` lines from 1.
A blocker is a line `> **Blocked:** T3.2 — reason` inside the task's section.
"""
import json
import re
import sys

TASK_RE = re.compile(r"^###\s+Task\s+([0-9]+[A-Za-z]?)\s*[:.\-—]\s*(.+?)\s*$")
STEP_RE = re.compile(r"^- \[( |x|X)\]\s+(.+?)\s*$")  # top level only: no indent
GOAL_RE = re.compile(r"^\*\*Goal:\*\*\s*(.+?)\s*$")
H1_RE = re.compile(r"^#\s+(.+?)\s*$")
BLOCK_RE = re.compile(r"^>\s*\*\*Blocked:\*\*\s*(T[0-9]+[A-Za-z]?(?:\.[0-9]+)?)\s*[—\-:]?\s*(.*)$")
LINK_RE = re.compile(r"^>\s*\*\*Live progress:\*\*")
PHASE_RE = re.compile(r"^##\s+Phase\s+([A-Za-z0-9]+)\s*[:.\-—]?\s*(.*?)\s*$", re.I)


def clean(md: str, limit: int = 180) -> str:
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", md)
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = " ".join(s.split())
    return s if len(s) <= limit else s[: limit - 1].rstrip() + "…"


def scan(lines):
    """Yield (line_index, kind, payload) for the plan's structural lines."""
    in_code, current, n = False, None, 0
    for i, raw in enumerate(lines):
        if raw.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if m := TASK_RE.match(raw):
            current, n = "T" + m.group(1), 0
            yield i, "task", (current, m.group(2))
        elif raw.startswith("## ") or raw.startswith("# "):
            if raw.startswith("# ") and (m := H1_RE.match(raw)):
                yield i, "h1", m.group(1)
            elif m := PHASE_RE.match(raw):
                yield i, "phase", (m.group(1), m.group(2))
            elif raw.startswith("## "):
                yield i, "phase", None
            current = None
        elif m := GOAL_RE.match(raw):
            yield i, "goal", m.group(1)
        elif current and (m := STEP_RE.match(raw)):
            n += 1
            yield i, "step", (f"{current}.{n}", m.group(1) != " ", m.group(2))
        elif current and (m := BLOCK_RE.match(raw)):
            yield i, "block", (m.group(1), m.group(2), current)


def state(text: str):
    title, goal, tasks, steps, blocks, phases, phase = None, "", [], [], {}, [], None
    for _, kind, p in scan(text.splitlines()):
        if kind == "phase":
            phase = p[0] if p else None
            if p and not any(x["id"] == p[0] for x in phases):
                phases.append({"id": p[0], "name": clean(f"Phase {p[0]}" + (f": {p[1]}" if p[1] else ""), 60)})
            continue
        if kind == "h1" and title is None:
            title = clean(p, 120)
        elif kind == "goal" and not goal:
            goal = clean(p, 400)
        elif kind == "task":
            tasks.append({"id": p[0], "s": "todo", "title": clean(p[1], 120), "phase": phase})
        elif kind == "step":
            steps.append({"id": p[0], "s": "done" if p[1] else "todo", "text": clean(p[2])})
        elif kind == "block":
            blocks[p[2]] = (p[0], p[1])
    for t in tasks:
        own = [s for s in steps if s["id"].split(".")[0] == t["id"]]
        if t["id"] in blocks:
            t["s"] = "blocked"
            target = blocks[t["id"]][0]
            for s in own:
                if s["id"] == target or (target == t["id"] and s["s"] == "todo"):
                    s["s"] = "blocked"
                    break
        elif own and all(s["s"] == "done" for s in own):
            t["s"] = "done"
        elif any(s["s"] == "done" for s in own):
            t["s"] = "doing"
    if blocks:
        run = "blocked"
    elif tasks and all(t["s"] == "done" for t in tasks):
        run = "finished"
    else:
        run = "running"
    return {"title": title or "Implementation plan", "goal": goal, "state": run, "phases": phases,
            "tasks": tasks, "steps": steps,
            "blockers": {k: v[1] for k, v in blocks.items()}}


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, path, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    text = open(path, encoding="utf-8").read()
    lines = text.splitlines()
    items = list(scan(lines))

    if cmd == "show":
        print(json.dumps(state(text), ensure_ascii=False, indent=1))
        return
    if cmd == "tick":
        ids = {s[2][0]: s[0] for s in items if s[1] == "step"}
        for sid in args:
            if sid not in ids:
                sys.exit(f"no step {sid}; known: {', '.join(ids)}")
            i = ids[sid]
            lines[i] = lines[i].replace("- [ ]", "- [x]", 1)
    elif cmd == "block":
        if len(args) != 2:
            sys.exit("usage: block PLAN.md T3.2 'reason'")
        sid, reason = args
        task = sid.split(".")[0]
        heads = [i for i, k, p in items if k == "task" and p[0] == task]
        if not heads:
            sys.exit(f"no task {task}")
        lines.insert(heads[0] + 1, "")
        lines.insert(heads[0] + 2, f"> **Blocked:** {sid} — {' '.join(reason.split())}")
    elif cmd == "unblock":
        task = args[0].split(".")[0]
        drop = {i for i, k, p in items if k == "block" and p[2] == task}
        if not drop:
            sys.exit(f"{task} has no blocker line")
        lines = [l for i, l in enumerate(lines) if i not in drop]
    elif cmd == "link":
        url, slug = args
        new = f"> **Live progress:** {url} · slug `{slug}`"
        existing = [i for i, l in enumerate(lines) if LINK_RE.match(l)]
        if existing:
            lines[existing[0]] = new
        else:
            h1 = next((i for i, k, _ in items if k == "h1"), -1)
            lines[h1 + 1:h1 + 1] = ["", new]
    else:
        sys.exit(__doc__)
    open(path, "w", encoding="utf-8").write("\n".join(lines) + ("\n" if text.endswith("\n") else ""))
    print(json.dumps({k: v for k, v in state("\n".join(lines)).items() if k in ("state", "blockers")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
