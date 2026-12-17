#!/usr/bin/env python3
"""Build the codebase-scout report page (bug hunt or potential discovery) from a findings JSON.

Usage:
    python3 build_report.py FINDINGS.json OUT_DIR

Writes OUT_DIR/index.html: a static report page with the data embedded (palette and type of
plan-runner's live-plan-progress board): conclusion, a unit x level triage matrix, the order to
act in, and a card per item grouped by level, filterable by unit and level. Prints the title to publish with, or exits non-zero
with every problem in the JSON listed (fix them all, then rerun).

FINDINGS.json (see ../examples/ and ../../potential-discovery/examples/):
{
  "kind": "bugs" | "ideas",
  "lang": "en" | "tr",
  "title": "Bookshelf bug hunt",              # page h1 and artifact title
  "scope": "repo @ a1b2c3d · 2026-12-17 · api, worker, mobile",
  "summary": "Conclusion first: what matters most and what to do.",
  "generated": "2026-12-17",                 # optional, shown in the footer
  "lanes": [{"id": "api", "name": "API", "note": "optional"}],
  "items": [{
     "id": "B1", "lane": "api", "title": "Full sentence title", "short": "2-4 word pill label",
     "level": "critical|medium|low"  (bugs)  |  "quick|small|larger"  (ideas),
     "verified": true,                       # bugs: line opened and confirmed; ideas: the code it builds on was opened
     "where": ["path/file.go:42"],
     "what": "...", "scenario": "...", "fix": "...", "effort": "~1 line", "note": "optional"
  }],
  "order": [{"title": "Sprint 1", "note": "why", "items": ["B1", "B3"]}],
  "known": ["already tracked items, one line each"],
  "checked": ["areas looked at that are fine"]
}
For ideas, "scenario" is why it pays and "fix" is what it builds on.
"""
import html
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "report.html"
LEVELS = {"bugs": ["critical", "medium", "low"], "ideas": ["quick", "small", "larger"]}
REQUIRED = {"bugs": ["what", "scenario", "fix", "where"], "ideas": ["what", "scenario", "fix", "effort"]}


def check(d: dict) -> list:
    errs = []
    kind = d.get("kind")
    if kind not in LEVELS:
        return ["kind must be 'bugs' or 'ideas'"]
    for k in ("title", "scope", "summary", "items"):
        if not d.get(k):
            errs.append(f"missing top-level '{k}'")
    lane_ids = {l.get("id") for l in d.get("lanes", [])}
    seen = set()
    for i, it in enumerate(d.get("items", [])):
        tag = it.get("id") or f"items[{i}]"
        if not it.get("id"):
            errs.append(f"{tag}: missing id")
        elif it["id"] in seen:
            errs.append(f"{tag}: duplicate id")
        seen.add(it.get("id"))
        if it.get("level") not in LEVELS[kind]:
            errs.append(f"{tag}: level must be one of {LEVELS[kind]}")
        if lane_ids and it.get("lane") not in lane_ids:
            errs.append(f"{tag}: lane {it.get('lane')!r} is not in lanes")
        if "verified" not in it:
            errs.append(f"{tag}: say verified true/false")
        for k in ["title"] + REQUIRED[kind]:
            if not it.get(k):
                errs.append(f"{tag}: missing '{k}'")
        if kind == "bugs" and it.get("verified") and not any(":" in w for w in it.get("where", [])):
            errs.append(f"{tag}: verified bug needs a file:line in 'where'")
    for o in d.get("order", []):
        for ref in o.get("items", []):
            if ref not in seen:
                errs.append(f"order '{o.get('title')}': unknown item {ref}")
    return errs


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    d = json.loads(src.read_text(encoding="utf-8"))
    errs = check(d)
    if errs:
        sys.exit("findings JSON has problems:\n- " + "\n- ".join(errs))
    kind = d["kind"]
    search = ("A static code-audit report: the conclusion on top, a triage matrix of codebase parts against "
              "severity with every finding as a coloured pill, a numbered fix order, and filterable cards "
              "with file references, scenario and fix. Like a bug triage report or security review summary." if kind == "bugs" else
              "A static product-discovery report: the conclusion on top, a matrix of codebase parts against "
              "effort with every feature idea as a coloured pill, a numbered suggested order, and filterable "
              "cards with what each builds on. Like an opportunity backlog or roadmap shortlist.")
    data = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    page = (TEMPLATE.read_text(encoding="utf-8")
            .replace("__LANG__", html.escape(d.get("lang", "en")))
            .replace("__PAGE_TITLE__", html.escape(d["title"]))
            .replace("__SEARCH__", html.escape(search))
            .replace("__DATA__", data))
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    n = len(d["items"])
    print(f"{out / 'index.html'}: {kind}, {n} items in {len(d.get('lanes', []))} lanes; publish title={d['title']!r}")


if __name__ == "__main__":
    main()
