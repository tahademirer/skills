"""Shared helpers: load seo.config.yaml and parse draft files.

The config is looked up from --config PATH, else ./seo.config.yaml, else docs/seo/seo.config.yaml.
"""
import os
import re
import sys

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("needs PyYAML: pip install pyyaml")

DEFAULTS = {
    "paths": {"content_log": "docs/seo/content-log.md", "keyword_map": "docs/seo/keyword-map.md",
              "drafts": "docs/seo/drafts", "facts": "docs/seo/facts.md", "rank_log": "docs/seo/rank-log.csv"},
    "serp": {"engine": "google", "google_domain": "google.com", "gl": "us", "hl": "en", "location": None,
             "key_file": "~/.config/seo/serpapi.env", "monthly_quota": 250, "reserve_for_rank_check": 40,
             "max_per_article": 3},
    "draft": {"required": ["title", "seo_title", "slug", "excerpt", "primary_query", "needs_expert_review"],
              "categories": [], "title_max": 200, "seo_title_max": 60, "excerpt": [110, 160], "slug_max": 120,
              "allowed_tags": ["p", "br", "strong", "em", "u", "ul", "ol", "li", "h2", "h3", "a", "blockquote"],
              "allowed_attrs": ["href", "target", "rel"], "words_warn_below": 700, "h2_min": 3,
              "internal_links_min": 2, "sources_heading": "Sources", "expert_review_topics": []},
    "forbidden": [],
    "export": {"file_prefix": "seo-drafts", "columns": [["title", "Title"], ["seo_title", "SEO title"],
               ["slug", "Slug"], ["excerpt", "Meta description"], ["category", "Category"],
               ["primary_query", "Primary query"], ["body", "Body HTML"]]},
    "intents": [],
}


def _merge(base, over):
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load_config(argv=None):
    argv = list(sys.argv if argv is None else argv)
    path = None
    if "--config" in argv:
        path = argv[argv.index("--config") + 1]
    else:
        for p in ("seo.config.yaml", "docs/seo/seo.config.yaml"):
            if os.path.exists(p):
                path = p
                break
    if not path:
        sys.exit("no seo.config.yaml found (looked in ./ and docs/seo/); pass --config PATH")
    cfg = _merge(DEFAULTS, yaml.safe_load(open(path, encoding="utf-8")) or {})
    if not cfg.get("site", {}).get("base_url"):
        sys.exit(f"{path}: site.base_url is required")
    cfg["_path"] = path
    return cfg


def positional(argv=None):
    """Arguments without flags (drops --flag and the value after --config)."""
    argv = list(sys.argv[1:] if argv is None else argv)
    out, skip = [], False
    for a in argv:
        if skip:
            skip = False
            continue
        if a == "--config":
            skip = True
            continue
        if not a.startswith("--"):
            out.append(a)
    return out


def read_draft(path):
    text = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        sys.exit(f"{path}: missing --- frontmatter ---")
    meta = yaml.safe_load(m.group(1)) or {}
    return meta, m.group(1), m.group(2).strip()


def serp_key(cfg):
    if os.environ.get("SERPAPI_KEY"):
        return os.environ["SERPAPI_KEY"]
    f = os.path.expanduser(cfg["serp"]["key_file"])
    if not os.path.exists(f):
        sys.exit(f"no SerpApi key: set SERPAPI_KEY or put SERPAPI_KEY=... in {f}")
    for line in open(f, encoding="utf-8"):
        if line.startswith("SERPAPI_KEY="):
            return line.split("=", 1)[1].strip()
    sys.exit(f"{f}: no SERPAPI_KEY= line")
