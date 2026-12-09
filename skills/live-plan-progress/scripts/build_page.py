#!/usr/bin/env python3
"""Build the live progress board for a checkbox implementation plan.

Usage:
    python3 build_page.py PLAN.md OUT_DIR [--title "Custom title"] [--lanes WAVES.json]

Writes three files to OUT_DIR:
  index.html  the page (static; it reads everything live from the artifact database)
  seed.json   the first contents of the database document `board/state`
  seed-ops.json  the `ops` array for the seeding db_write (board/state + first log entry), one line

Statuses come from the plan file (ticked boxes, `> **Blocked:**` lines; see plan_state.py), so a
rebuild mid-plan reproduces the current state.

Lanes (the lines on the map): by default the plan's `## Phase X: name` headings, or one lane
"Plan" when it has none. --lanes takes the JSON that parallel-plan-execution's wave_plan.py
--json prints, and makes one lane per wave instead.
"""
import argparse
import datetime as dt
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from plan_state import state  # noqa: E402

TEMPLATE = HERE.parent / "template.html"
STATUS = {"todo": "todo", "doing": "running", "done": "done", "blocked": "blocked", "skipped": "skipped"}


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("out_dir")
    ap.add_argument("--title")
    ap.add_argument("--lanes", help="wave_plan.py --json output")
    a = ap.parse_args()

    plan = pathlib.Path(a.plan)
    st = state(plan.read_text(encoding="utf-8"))
    if not st["tasks"]:
        sys.exit("no '### Task N: ...' headings found; is this a checkbox plan?")
    title = a.title or st["title"]

    if a.lanes:
        waves = json.loads(pathlib.Path(a.lanes).read_text(encoding="utf-8"))
        lanes, lane_of = [], {}
        if waves.get("done"):
            lanes.append({"id": "W0", "name": "Already done"})
            lane_of.update({t: "W0" for t in waves["done"]})
        for i, ids in enumerate(waves["waves"], 1):
            lanes.append({"id": f"W{i}", "name": f"Wave {i}",
                          "note": f"{len(ids)} in parallel" if len(ids) > 1 else "alone"})
            lane_of.update({t: f"W{i}" for t in ids})
    elif st["phases"]:
        lanes = st["phases"]
        lane_of = {t["id"]: t["phase"] for t in st["tasks"]}
    else:
        lanes, lane_of = [{"id": "P", "name": "Plan"}], {}

    tasks = {}
    for t in st["tasks"]:
        own = [s for s in st["steps"] if s["id"].split(".")[0] == t["id"]]
        tasks[t["id"]] = {
            "n": t["id"][1:], "title": t["title"], "lane": lane_of.get(t["id"]) or lanes[0]["id"],
            "s": STATUS[t["s"]],
            "steps": {s["id"].split(".")[1]: {"t": s["text"], "s": s["s"]} for s in own},
        }
    seed = {"title": title, "goal": st["goal"], "source": str(plan), "state": st["state"],
            "lanes": lanes, "tasks": tasks}

    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("__PAGE_TITLE__", esc(title + " · progress")).replace("__TITLE__", esc(title))

    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    (out / "seed.json").write_text(json.dumps(seed, ensure_ascii=False, indent=1), encoding="utf-8")
    now = dt.datetime.now().astimezone()
    ops = [{"op": "set", "path": "board/state", "data": seed},
           {"op": "set", "path": f"log/{now.strftime('%Y%m%dT%H%M%S')}-start",
            "data": {"at": now.isoformat(timespec="seconds"), "kind": "start", "msg": "Board published"}}]
    (out / "seed-ops.json").write_text(json.dumps(ops, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{out}/index.html, seed.json, seed-ops.json: {len(tasks)} tasks in {len(lanes)} lanes, state={st['state']}, "
          f"publish title={title + ' · progress'!r}")


if __name__ == "__main__":
    main()
