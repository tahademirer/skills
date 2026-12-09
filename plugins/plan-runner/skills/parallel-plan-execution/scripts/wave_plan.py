#!/usr/bin/env python3
"""Group a checkbox implementation plan's tasks into waves that can run in parallel.

    python3 wave_plan.py PLAN.md [--dep T2:T1 ...] [--max-parallel 3] [--json]

Reads per task (`### Task N: name`, optionally under `## Phase X: name` headings):
  Files:      `- Create:` / `- Modify:` / `- Test:` / `- Delete:` lines, backticked paths
              (`.down.sql`-style shorthand expands from the previous path)
  Interfaces: `- Produces:` / `- Consumes:` (and their nested bullets): Type.Method, func (r *Type) Method,
              func Name(, and HTTP endpoints like `POST /api/x`
  Explicit:   `**Depends on:** Task 1, Task 3` or `**Depends on:** Phase A`
Adds from the command line: --dep LATER:EARLIER for dependencies the plan doesn't declare.

Rules:
  hard dependency  (consumes what another task produces, Depends on, --dep) -> strictly later wave
  conflict         (same file, implied lockfile, same numbered-file prefix in one dir) -> not the same wave
  no Files block   -> unknown footprint: the task runs alone in its wave
  fully ticked task -> already done, left out
"""
import argparse
import json
import os
import re
import sys

TASK_RE = re.compile(r"^###\s+Task\s+([0-9]+[A-Za-z]?)\s*[:.\-—]\s*(.+?)\s*$")
PHASE_RE = re.compile(r"^##\s+(?:Phase\s+)?([A-Za-z0-9]+)\s*[:.\-—]\s*(.+?)\s*$")
STEP_RE = re.compile(r"^- \[( |x|X)\]")
FILE_RE = re.compile(r"^\s*-\s*(Create|Modify|Test|Delete)\s*:\s*(.+)$", re.I)
IFACE_RE = re.compile(r"^\s*-\s*(Produces|Consumes)\s*:\s*(.*)$", re.I)
DEPS_RE = re.compile(r"^\*\*Depends on:\*\*\s*(.+)$", re.I)
TICK = re.compile(r"`([^`]+)`")
SYM_METHOD = re.compile(r"func\s*\(\s*\w+\s+\*?(\w+)\s*\)\s*(\w+)")
SYM_DOTTED = re.compile(r"\b([A-Z]\w*)\.([A-Za-z_]\w*)\b")
SYM_FUNC = re.compile(r"func\s+([A-Za-z_]\w*)\s*\(")
SYM_HTTP = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\s+(/[^\s`,;)]+)")
LOCKS = {"package.json": ["package-lock.json", "pnpm-lock.yaml", "yarn.lock"], "go.mod": ["go.sum"],
         "Cargo.toml": ["Cargo.lock"], "pyproject.toml": ["poetry.lock", "uv.lock"], "Gemfile": ["Gemfile.lock"]}
SEQ = re.compile(r"^(\d{3,})_")


def symbols(text):
    out = set()
    for m in SYM_METHOD.finditer(text):
        out.add(f"{m.group(1)}.{m.group(2)}")
    text_wo_func = SYM_METHOD.sub(" ", text)
    for m in SYM_DOTTED.finditer(text_wo_func):
        out.add(f"{m.group(1)}.{m.group(2)}")
    for m in SYM_FUNC.finditer(text_wo_func):
        out.add(m.group(1))
    for m in SYM_HTTP.finditer(text):
        out.add(f"{m.group(1)} {m.group(2)}")
    return out


def parse(text):
    tasks, phase, cur, in_code, iface_mode = [], None, None, False, None
    for raw in text.splitlines():
        if raw.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if m := TASK_RE.match(raw):
            cur = {"id": "T" + m.group(1), "title": m.group(2), "phase": phase, "files": [], "has_files": False,
                   "produces": set(), "consumes": set(), "deps_raw": [], "steps": 0, "ticked": 0}
            tasks.append(cur)
            iface_mode = None
            continue
        if raw.startswith("## "):
            m = PHASE_RE.match(raw)
            phase = m.group(1) if m and "phase" in raw.lower() else None
            cur = None
            continue
        if not cur:
            continue
        if STEP_RE.match(raw):
            cur["steps"] += 1
            cur["ticked"] += raw[3] in "xX"
            iface_mode = None
            continue
        if m := FILE_RE.match(raw):
            cur["has_files"] = True
            prev = None
            for p in TICK.findall(m.group(2)):
                p = re.sub(r":\d+(-\d+)?$", "", p.strip())  # `file.go:170-186` -> file.go
                if p.startswith(".") and prev:  # shorthand: `.down.sql` after `x/0042_a.up.sql`
                    base, name = os.path.split(prev)
                    p = os.path.join(base, name.split(".")[0] + p)
                elif "/" not in p and prev:  # bare `B.tsx` after `src/pages/A.tsx` -> src/pages/B.tsx
                    p = os.path.join(os.path.dirname(prev), p)
                cur["files"].append(p)
                prev = p
            iface_mode = None
            continue
        if m := IFACE_RE.match(raw):
            iface_mode = m.group(1).lower()
            cur[iface_mode] |= symbols(m.group(2))
            if iface_mode == "consumes":
                cur["deps_raw"] += re.findall(r"Task\s+[0-9]+[A-Za-z]?", m.group(2))
            continue
        if iface_mode and raw.startswith("  ") and raw.strip().startswith("-"):
            cur[iface_mode] |= symbols(raw)
            if iface_mode == "consumes":
                cur["deps_raw"] += re.findall(r"Task\s+[0-9]+[A-Za-z]?", raw)
            continue
        if raw.strip() and not raw.startswith("  "):
            iface_mode = None
        if m := DEPS_RE.match(raw.strip()):
            cur["deps_raw"].append(m.group(1))
    return tasks


def footprint(t):
    fp = set(t["files"])
    for f in t["files"]:
        d, name = os.path.split(f)
        for lock in LOCKS.get(name, []):
            fp.add(os.path.join(d, lock))
    return fp


def seq_keys(t):
    keys = set()
    for f in t["files"]:
        d, name = os.path.split(f)
        if m := SEQ.match(name):
            keys.add((d, m.group(1)))
    return keys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--dep", action="append", default=[], help="LATER:EARLIER, e.g. T2:T1")
    ap.add_argument("--max-parallel", type=int, default=3)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    all_tasks = parse(open(a.plan, encoding="utf-8").read())
    if not all_tasks:
        sys.exit("no '### Task N: ...' headings found")
    done = [t["id"] for t in all_tasks if t["steps"] and t["ticked"] == t["steps"]]
    tasks = [t for t in all_tasks if t["id"] not in done]
    ids = [t["id"] for t in tasks]
    by = {t["id"]: t for t in tasks}
    warnings, deps = [], {i: {} for i in ids}  # deps[later][earlier] = reason

    producers, type_producers = {}, {}
    for t in all_tasks:
        for s in t["produces"]:
            producers.setdefault(s, []).append(t["id"])
            if "." in s and " " not in s:
                type_producers.setdefault(s.split(".")[0], []).append(t["id"])
    for t in tasks:
        for s in sorted(t["consumes"]):
            ps, how = [p for p in producers.get(s, []) if p != t["id"]], f"consumes {s}"
            if not ps and "." in s and " " not in s:
                ps = [p for p in type_producers.get(s.split(".")[0], []) if p != t["id"]]
                how = f"consumes {s} (matched by type {s.split('.')[0]})"
                if ps:
                    warnings.append(f"{t['id']} consumes {s}: no exact producer, assumed {', '.join(ps)} by type name")
            if not ps:
                warnings.append(f"{t['id']} consumes {s}, which no task produces (existing code? check)")
            for p in ps:
                if p in by:
                    deps[t["id"]].setdefault(p, how)
        for raw in t["deps_raw"]:
            for m in re.finditer(r"Task\s+([0-9]+[A-Za-z]?)|Phase\s+([A-Za-z0-9]+)", raw):
                targets = ["T" + m.group(1)] if m.group(1) else [x["id"] for x in all_tasks if x["phase"] == m.group(2)]
                for d in targets:
                    if d in by and d != t["id"]:
                        deps[t["id"]].setdefault(d, "named in Depends on / Consumes")
    for spec in a.dep:
        later, earlier = spec.split(":")
        if later in by and earlier in by:
            deps[later][earlier] = "--dep (controller ruling)"
        elif earlier not in done:
            sys.exit(f"--dep {spec}: unknown task")

    fps = {i: footprint(by[i]) for i in ids}
    seqs = {i: seq_keys(by[i]) for i in ids}

    def conflict(x, y):
        if not by[x]["has_files"] or not by[y]["has_files"]:
            return "unknown footprint (no Files block)"
        if shared := fps[x] & fps[y]:
            real = sorted(shared & (set(by[x]["files"]) | set(by[y]["files"])))
            return "both touch " + (", ".join(real) if real else "a lockfile (" + os.path.dirname(sorted(shared)[0]) + ")")
        if col := seqs[x] & seqs[y]:
            d, n = sorted(col)[0]
            return f"numbered-file collision {d}/{n}_* (renumber one before dispatch)"
        return None

    for i in ids:
        for j in ids:
            if i < j and (c := conflict(i, j)) and "collision" in c:
                warnings.append(f"{i} and {j}: {c}")
        if not by[i]["has_files"]:
            warnings.append(f"{i} has no Files block: it runs alone; add one to the plan to parallelise it")

    # topological order, stable by plan order
    order, placed = [], set()
    while len(order) < len(ids):
        ready = [i for i in ids if i not in placed and all(d in placed for d in deps[i])]
        if not ready:
            sys.exit("dependency cycle among: " + ", ".join(i for i in ids if i not in placed))
        order.append(ready[0])
        placed.add(ready[0])

    wave, waves, why = {}, {}, {}
    for i in order:
        w = 1 + max((wave[d] for d in deps[i]), default=0)
        notes = [f"after {d}: {r}" for d, r in deps[i].items()]
        while True:
            clash = [(j, conflict(i, j)) for j in waves.get(w, []) if conflict(i, j)]
            if not clash and len(waves.get(w, [])) < a.max_parallel:
                break
            notes += [f"not with {j}: {c}" for j, c in clash] or [f"wave {w} full (--max-parallel {a.max_parallel})"]
            w += 1
        wave[i] = w
        waves.setdefault(w, []).append(i)
        why[i] = notes

    result = {"done": done, "waves": [waves[w] for w in sorted(waves)],
              "tasks": {i: {"title": by[i]["title"], "phase": by[i]["phase"], "wave": wave[i],
                            "files": sorted(fps[i]), "why": why[i]} for i in ids},
              "warnings": warnings}
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return
    print(f"# Wave plan: {a.plan}\n")
    if done:
        print(f"Already done (all boxes ticked): {', '.join(done)}\n")
    print("| Wave | Task | Title | Waits for / kept apart from |\n|---|---|---|---|")
    for w in sorted(waves):
        for i in waves[w]:
            print(f"| {w} | {i} | {by[i]['title']} | {'; '.join(why[i]) or 'nothing'} |")
    print(f"\n{len(ids)} tasks in {len(waves)} waves (sequential would be {len(ids)}).")
    if warnings:
        print("\n## Warnings\n")
        for w in warnings:
            print(f"- {w}")


if __name__ == "__main__":
    main()
