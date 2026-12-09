#!/usr/bin/env python3
"""Fetch Google results through SerpApi for a list of queries, with a quota guard.

Usage:
  python3 serp_run.py --quota                         # searches left this month (spends none)
  python3 serp_run.py <workdir> <max> [--dry-run]     # queries from <workdir>/serp_targets.txt
Locale (google_domain, gl, hl, location) comes from seo.config.yaml `serp`. Each answer is cached as
<workdir>/serp/<query>.json and never fetched twice. A run refuses to dip into the reserve kept for
the monthly rank check (`serp.reserve_for_rank_check`) unless --use-reserve is given.
The key comes from $SERPAPI_KEY or the config's key_file; it is never printed.
"""
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

from seo_config import load_config, positional, serp_key


def left(key):
    d = json.load(urllib.request.urlopen("https://serpapi.com/account.json?" + urllib.parse.urlencode({"api_key": key}), timeout=30))
    return d.get("total_searches_left", d.get("plan_searches_left"))


def summary(d):
    org = [(r.get("position"), r.get("link", "")) for r in d.get("organic_results", [])[:10]]
    paa = [q.get("question") for q in d.get("related_questions", [])]
    return org, paa


def main():
    cfg = load_config()
    s = cfg["serp"]
    if "--quota" in sys.argv:
        print("searches left:", left(serp_key(cfg)))
        return
    args = positional()
    if len(args) < 2:
        sys.exit(__doc__)
    work, n = pathlib.Path(args[0]), int(args[1])
    targets = [q.strip() for q in (work / "serp_targets.txt").read_text(encoding="utf-8").splitlines() if q.strip()][:n]
    cache = work / "serp"
    cache.mkdir(parents=True, exist_ok=True)
    todo = [q for q in targets if not (cache / (re.sub(r"\W+", "_", q) + ".json")).exists()]
    print(f"{len(targets)} targets, {len(targets) - len(todo)} cached, {len(todo)} to fetch")
    if "--dry-run" in sys.argv:
        for q in todo:
            print("  would fetch:", q)
        return
    key = serp_key(cfg)
    if todo:
        remaining = left(key)
        floor = 0 if "--use-reserve" in sys.argv else s["reserve_for_rank_check"]
        if remaining is not None and remaining - len(todo) < floor:
            sys.exit(f"only {remaining} searches left; fetching {len(todo)} would go below the reserve of {floor}. "
                     "Use cached/older SERP data, fewer queries, or --use-reserve.")
    for q in todo:
        p = {"engine": s["engine"], "q": q, "google_domain": s["google_domain"], "gl": s["gl"], "hl": s["hl"],
             "num": 10, "api_key": key}
        if s.get("location"):
            p["location"] = s["location"]
        try:
            d = json.load(urllib.request.urlopen("https://serpapi.com/search.json?" + urllib.parse.urlencode(p), timeout=60))
        except Exception as e:  # noqa: BLE001
            print("ERR", q, type(e).__name__)
            continue
        d.pop("search_metadata", None)
        d.pop("search_parameters", None)
        (cache / (re.sub(r"\W+", "_", q) + ".json")).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        time.sleep(0.5)
    for q in targets:
        f = cache / (re.sub(r"\W+", "_", q) + ".json")
        if f.exists():
            org, paa = summary(json.loads(f.read_text(encoding="utf-8")))
            print(f"\n## {q}")
            for pos, link in org[:5]:
                print(f"  {pos}. {link}")
            for x in paa[:6]:
                print(f"  PAA: {x}")


if __name__ == "__main__":
    main()
