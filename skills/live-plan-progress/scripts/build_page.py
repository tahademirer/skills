#!/usr/bin/env python3
"""Build a live progress page (index.html) from a checkbox implementation plan.

Usage:
    python3 build_page.py PLAN.md OUT_DIR [--title "Custom title"] [--log-from OLD_INDEX.html]

Statuses come from the plan file (ticked boxes, `> **Blocked:**` lines; see plan_state.py),
so a rebuild mid-plan reproduces the current state. --log-from copies the activity log of a
previously published page (read it with read_artifact and save it) into the new one.

The data is written one record per line so `edit_version` can flip a single
status with a unique anchor such as  "id":"T3","s":"todo"  ->  "id":"T3","s":"doing".
"""
import argparse
import datetime as dt
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from plan_state import state  # noqa: E402

TEMPLATE = HERE.parent / "template.html"


def j(obj) -> str:
    # compact, keep non-ASCII readable, make it safe inside <script>
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def old_log(path):
    html = pathlib.Path(path).read_text(encoding="utf-8")
    m = re.search(r'id="plan-data">\s*(.*?)\s*</script>', html, re.S)
    if not m:
        sys.exit(f"{path}: no plan-data block")
    return json.loads(m.group(1))["log"]


def render(st, source, log):
    lines = ["{", f'"plan":{j({"title": st["title"], "goal": st["goal"], "source": source})},',
             f'"state":"{st["state"]}",', '"tasks":[']
    lines += [j(t) + ("," if i < len(st["tasks"]) - 1 else "") for i, t in enumerate(st["tasks"])]
    lines += ["],", '"steps":[']
    lines += [j(s) + ("," if i < len(st["steps"]) - 1 else "") for i, s in enumerate(st["steps"])]
    lines += ["],", '"log":[']
    lines += [j(e) + ("," if i < len(log) - 1 else "") for i, e in enumerate(log)]
    lines += ["]", "}"]
    return "\n".join(lines)


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("out_dir")
    ap.add_argument("--title")
    ap.add_argument("--log-from")
    a = ap.parse_args()

    plan = pathlib.Path(a.plan)
    st = state(plan.read_text(encoding="utf-8"))
    if not st["tasks"]:
        sys.exit("no '### Task N: ...' headings found; is this a checkbox plan?")
    if a.title:
        st["title"] = a.title
    now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    log = old_log(a.log_from) if a.log_from else []
    log.insert(0, {"at": now, "kind": "start" if not log else "note",
                   "msg": "Progress page published" if not log else "Page rebuilt from the plan"})
    data = render(st, str(plan), log)

    page = TEMPLATE.read_text(encoding="utf-8")
    page = (page.replace("__PAGE_TITLE__", esc(st["title"] + " · progress"))
                .replace("__TITLE__", esc(st["title"]))
                .replace("__DATA__", data))
    if page.count('"log":[') != 1 or len(re.findall(r'"state":"[a-z]+"', page)) != 1:
        sys.exit("an edit anchor is not unique in the built page; edits would be ambiguous")

    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    print(f"{out / 'index.html'}: {len(st['tasks'])} tasks, {len(st['steps'])} steps, "
          f"state={st['state']}, publish title={st['title'] + ' · progress'!r}")


if __name__ == "__main__":
    main()
