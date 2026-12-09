#!/usr/bin/env python3
"""Pull Search Console performance data (read-only) into JSON files.

Usage: python3 gsc_pull.py <outdir> [property] [--days 486] [--config seo.config.yaml]
  property defaults to the config's site.gsc_property (e.g. sc-domain:example.com).
Writes gsc_date.json, gsc_query.json, gsc_page.json, gsc_query_page.json.

Auth: Application Default Credentials with the webmasters.readonly scope, e.g.
  gcloud auth application-default login --impersonate-service-account=<reader>@<project>.iam.gserviceaccount.com \
      --scopes=https://www.googleapis.com/auth/webmasters.readonly
Set GOOGLE_CLOUD_QUOTA_PROJECT=<project> when the credentials need a quota project.
Needs: pip install google-auth requests
"""
import datetime as dt
import json
import os
import sys
import urllib.parse

from seo_config import load_config, positional

try:
    import google.auth
    import google.auth.transport.requests as tr
except ImportError:  # pragma: no cover
    sys.exit("needs google-auth and requests: pip install google-auth requests")


def main():
    cfg = load_config()
    args = positional()
    if not args:
        sys.exit(__doc__)
    out = args[0]
    prop = args[1] if len(args) > 1 else cfg["site"].get("gsc_property")
    if not prop:
        sys.exit("no property: pass one or set site.gsc_property")
    days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 486
    os.makedirs(out, exist_ok=True)
    headers = {}
    if os.environ.get("GOOGLE_CLOUD_QUOTA_PROJECT"):
        headers["x-goog-user-project"] = os.environ["GOOGLE_CLOUD_QUOTA_PROJECT"]
    creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
    s = tr.AuthorizedSession(creds)
    site = urllib.parse.quote(prop, safe="")
    end = dt.date.today() - dt.timedelta(days=3)
    start = end - dt.timedelta(days=days)

    def q(dims, limit=25000):
        rows, i = [], 0
        while True:
            r = s.post(f"https://www.googleapis.com/webmasters/v3/sites/{site}/searchAnalytics/query", headers=headers,
                       json={"startDate": str(start), "endDate": str(end), "dimensions": dims, "rowLimit": limit,
                             "startRow": i, "dataState": "final"}).json()
            if "error" in r:
                sys.exit(f"GSC error: {r['error'].get('message', r['error'])}")
            batch = r.get("rows", [])
            rows += batch
            if len(batch) < limit:
                return rows
            i += limit

    for name, dims in [("date", ["date"]), ("query", ["query"]), ("page", ["page"]), ("query_page", ["query", "page"])]:
        rows = q(dims)
        with open(f"{out}/gsc_{name}.json", "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False)
        print(f"{name}: {len(rows)} rows")
    print(f"{prop}: {start} .. {end}")


if __name__ == "__main__":
    main()
