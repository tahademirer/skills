#!/usr/bin/env python3
"""Validate a content draft against the project's seo.config.yaml.

Usage: python3 check_draft.py <draft.md> [--sitemap] [--config seo.config.yaml]
  --sitemap  also check that internal links are live: listed in the sitemap, or answering 200
Exit 1 on any ERROR. WARNs do not fail.
"""
import re
import sys
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urlparse

from seo_config import load_config, positional, read_draft

UA = {"User-Agent": "Mozilla/5.0 (compatible; seo-content-check)"}


class Body(HTMLParser):
    def __init__(self, tags, attrs):
        super().__init__()
        self.tags, self.attrs = set(tags), set(attrs)
        self.bad, self.links, self.words, self.h2, self.headings, self._h = [], [], 0, 0, [], None

    def handle_starttag(self, tag, attrs):
        if tag not in self.tags:
            self.bad.append(f"tag <{tag}>")
        if tag in ("h2", "h3"):
            self._h = ""
            self.h2 += tag == "h2"
        for k, v in attrs:
            if k not in self.attrs:
                self.bad.append(f"attribute {k} on <{tag}>")
            if k == "href":
                self.links.append(v or "")

    def handle_endtag(self, tag):
        if tag in ("h2", "h3") and self._h is not None:
            self.headings.append(self._h.strip())
            self._h = None

    def handle_data(self, data):
        self.words += len(data.split())
        if self._h is not None:
            self._h += data


def host(u):
    return (urlparse(u).hostname or "").removeprefix("www.")


def status(url):
    try:
        return urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers=UA), timeout=20).status
    except Exception as ex:  # noqa: BLE001
        return getattr(ex, "code", None)


def main():
    cfg = load_config()
    args = positional()
    if not args:
        sys.exit(__doc__)
    d, site = cfg["draft"], cfg["site"]
    meta, raw_meta, body = read_draft(args[0])
    errs, warns = [], []

    for k in d["required"]:
        if meta.get(k) in (None, "", []):
            errs.append(f"frontmatter: missing {k}")
    if len(str(meta.get("title", ""))) > d["title_max"]:
        errs.append(f"title > {d['title_max']} chars")
    st = str(meta.get("seo_title", ""))
    if len(st) > d["seo_title_max"]:
        errs.append(f"seo_title is {len(st)} chars; max {d['seo_title_max']}")
    ex = str(meta.get("excerpt", ""))
    lo, hi = d["excerpt"]
    if not lo <= len(ex) <= hi:
        errs.append(f"excerpt (meta description) is {len(ex)} chars; keep {lo}-{hi}")
    slug = str(meta.get("slug", ""))
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug) or len(slug) > d["slug_max"]:
        errs.append(f"slug must be lowercase ascii words joined by '-' (max {d['slug_max']})")
    if d["categories"] and meta.get("category") not in d["categories"]:
        errs.append(f"category must be one of {d['categories']}")
    pq = str(meta.get("primary_query", "")).lower()
    if pq and pq.split()[0] not in st.lower():
        warns.append("seo_title does not contain the primary query's first word; put the query first")

    b = Body(d["allowed_tags"], d["allowed_attrs"])
    b.feed(body)
    errs += [f"body: {x}" for x in sorted(set(b.bad))]
    if re.search(r"<h1\b", body, re.I):
        errs.append("body must not contain <h1> (the title is the H1)")
    for h in b.links:
        if not re.match(r"^(https?:|mailto:|tel:)", h):
            errs.append(f"link is not absolute: {h}")
    if b.words < d["words_warn_below"]:
        warns.append(f"only {b.words} words")
    if b.h2 < d["h2_min"]:
        warns.append(f"only {b.h2} <h2> sections")

    text = (body + " " + raw_meta).lower()
    for rule in cfg["forbidden"]:
        if re.search(rule["pattern"], text, re.I):
            errs.append(f"forbidden /{rule['pattern']}/: {rule.get('why', '')}")
    for rx in d["expert_review_topics"]:
        if re.search(rx, text, re.I) and not meta.get("needs_expert_review"):
            errs.append(f"topic matches /{rx}/ but needs_expert_review is not true")
    if d["sources_heading"] and d["sources_heading"].lower() not in [h.lower() for h in b.headings]:
        warns.append(f"no '{d['sources_heading']}' heading; factual claims need primary sources")

    own = {host(site["base_url"])} | {h.removeprefix("www.") for h in site.get("extra_live_hosts", [])}
    internal = [h for h in b.links if host(h) in own]
    if len(internal) < d["internal_links_min"]:
        warns.append(f"{len(internal)} internal links; aim for at least {d['internal_links_min']}")

    if "--sitemap" in sys.argv and internal:
        sm = urllib.request.urlopen(urllib.request.Request(site.get("sitemap") or site["base_url"].rstrip("/") + "/sitemap.xml",
                                                           headers=UA), timeout=20).read().decode()
        locs = {u.rstrip("/") for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", sm)}
        for h in internal:
            u = h.split("#")[0].rstrip("/")
            if u in locs or u == site["base_url"].rstrip("/"):
                continue
            code = status(u)
            if code != 200:
                errs.append(f"internal link not in sitemap and not live (HTTP {code}): {h}")

    for w in warns:
        print("WARN ", w)
    for e in errs:
        print("ERROR", e)
    print(f"{'FAIL' if errs else 'OK'}: {b.words} words, {b.h2} h2, {len(b.links)} links ({len(internal)} internal)")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
