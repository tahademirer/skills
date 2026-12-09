#!/usr/bin/env python3
"""Bundle finished drafts for the owner's review and CMS entry.

Usage: python3 export_batch.py <out_dir> <slug> [<slug> ...] [--config seo.config.yaml]
Reads <paths.drafts>/<slug>.md and writes:
  <out_dir>/<export.file_prefix>-<date>.xlsx
      sheet "Posts":   one row per draft, columns in the CMS's field order (export.columns)
      sheet "Review":  every owner_review item (what a human must check before publishing)
      sheet "Sources": every frontmatter source
  <out_dir>/posts.json   the same posts as JSON (for scripted or browser-driven CMS entry)
Needs: pip install openpyxl pyyaml
"""
import datetime
import json
import os
import sys

from seo_config import load_config, positional, read_draft

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
except ImportError:  # pragma: no cover
    sys.exit("needs openpyxl: pip install openpyxl")


def cell(v):
    if isinstance(v, list):
        return ", ".join(map(str, v))
    if isinstance(v, bool):
        return "yes" if v else "no"
    return "" if v is None else v


def main():
    cfg = load_config()
    args = positional()
    if len(args) < 2:
        sys.exit(__doc__)
    out, slugs = args[0], args[1:]
    cols = cfg["export"]["columns"]
    os.makedirs(out, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Posts"
    ws.append(["#"] + [c[1] for c in cols])
    rv = wb.create_sheet("Review")
    rv.append(["#", "Slug", "Check before publishing"])
    src = wb.create_sheet("Sources")
    src.append(["Slug", "Source"])
    posts = []
    for i, slug in enumerate(slugs, 1):
        meta, _, body = read_draft(os.path.join(cfg["paths"]["drafts"], slug + ".md"))
        if len(body) >= 32000:
            sys.exit(f"{slug}: body is {len(body)} chars, too long for one spreadsheet cell")
        rec = dict(meta, body=body)
        ws.append([i] + [cell(rec.get(c[0])) for c in cols])
        for item in meta.get("owner_review") or []:
            rv.append([i, slug, item])
        for s in meta.get("sources") or []:
            src.append([slug, s])
        posts.append({c[0]: rec.get(c[0]) for c in cols})
    for cell_ in ws[1]:
        cell_.font = Font(bold=True, color="FFFFFF")
        cell_.fill = PatternFill("solid", fgColor="2F5D50")
    for sheet in (ws, rv, src):
        for row in sheet.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        for col in sheet.columns:
            sheet.column_dimensions[col[0].column_letter].width = min(60, max(8, max(len(str(c.value or "")) for c in col[:3]) + 2))
    ws.freeze_panes = "B2"
    x = os.path.join(out, f"{cfg['export']['file_prefix']}-{datetime.date.today().isoformat()}.xlsx")
    wb.save(x)
    with open(os.path.join(out, "posts.json"), "w", encoding="utf-8") as fh:
        json.dump(posts, fh, ensure_ascii=False, indent=1)
    print(x)
    print(os.path.join(out, "posts.json"))


if __name__ == "__main__":
    main()
