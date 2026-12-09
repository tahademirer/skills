#!/usr/bin/env python3
"""Merge Google Ads Keyword Planner exports with Search Console data and classify intent.

Usage: python3 kp_merge.py <workdir> [--top 25] [--config seo.config.yaml]
Reads  <workdir>/kp/*.csv       Keyword Planner "Download keyword ideas" CSVs (UTF-16, tab-separated;
                                UTF-8 / comma files work too)
       <workdir>/gsc_query.json optional, from gsc_pull.py: adds your current impressions and position
Writes <workdir>/kw_all.csv     kw, vol, comp, bid_hi, intent, gsc_impr, gsc_pos, src
Intent: the config's `intents` list of [name, regex]; the first match wins, else "other".
Prints volume per intent and the top keywords of each.
"""
import collections
import csv
import glob
import io
import json
import os
import re
import sys

from seo_config import load_config, positional


def read_kp(path):
    raw = open(path, "rb").read()
    text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig")
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if re.match(r"keyword[\t,]", l.lower())), 0)
    body = "\n".join(lines[start:])
    delim = "\t" if "\t" in lines[start] else ","
    return csv.DictReader(io.StringIO(body), delimiter=delim)


def number(v):
    v = (v or "").strip().replace(" ", "")
    if not v:
        return None
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", v):
        v = re.sub(r"[.,]", "", v)
    try:
        return float(v.replace(",", "."))
    except ValueError:
        return None


def main():
    cfg = load_config()
    args = positional()
    if not args:
        sys.exit(__doc__)
    work = args[0]
    top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 25
    intents = [(n, re.compile(rx, re.I)) for n, rx in cfg["intents"]]
    rows = {}
    files = sorted(glob.glob(os.path.join(work, "kp", "*.csv")))
    if not files:
        sys.exit(f"no Keyword Planner CSVs in {work}/kp/")
    for f in files:
        for r in read_kp(f):
            k = (r.get("Keyword") or "").strip().lower()
            if not k:
                continue
            vol = int(number(r.get("Avg. monthly searches")) or 0)
            if k not in rows or vol > rows[k]["vol"]:
                rows[k] = {"kw": k, "vol": vol, "comp": r.get("Competition", ""),
                           "bid_hi": number(r.get("Top of page bid (high range)")), "src": os.path.basename(f)}
    gsc = {}
    gp = os.path.join(work, "gsc_query.json")
    if os.path.exists(gp):
        gsc = {r["keys"][0]: r for r in json.load(open(gp, encoding="utf-8"))}
    for r in rows.values():
        g = gsc.get(r["kw"])
        r["gsc_impr"] = int(g["impressions"]) if g else 0
        r["gsc_pos"] = round(g["position"], 1) if g else None
        r["intent"] = next((n for n, rx in intents if rx.search(r["kw"])), "other")
    out = sorted(rows.values(), key=lambda r: -r["vol"])
    with open(os.path.join(work, "kw_all.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["kw", "vol", "comp", "bid_hi", "intent", "gsc_impr", "gsc_pos", "src"])
        w.writeheader()
        w.writerows(out)
    agg = collections.defaultdict(lambda: [0, 0])
    for r in out:
        agg[r["intent"]][0] += 1
        agg[r["intent"]][1] += r["vol"]
    print(f"{len(out)} unique keywords from {len(files)} files -> {work}/kw_all.csv")
    for k, (n, v) in sorted(agg.items(), key=lambda x: -x[1][1]):
        print(f"{k:16} n={n:5} vol={v}")
    for name, _ in intents:
        best = [r for r in out if r["intent"] == name][:top]
        if best:
            print(f"\n== {name}")
            print("  " + " | ".join(f"{r['kw']} {r['vol']}" + (f" (you: pos {r['gsc_pos']})" if r["gsc_pos"] else "") for r in best))


if __name__ == "__main__":
    main()
