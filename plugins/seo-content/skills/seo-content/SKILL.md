---
name: seo-content
description: Use when asked to write, plan, refresh or measure SEO content for a site that has (or should get) a seo.config.yaml — guide/blog articles one at a time or as a parallel batch, briefs from a keyword map, meta titles and descriptions, FAQ sections, fixing outdated live posts, exporting drafts for review or CMS entry, keyword research from Keyword Planner and Search Console, monthly rank, traffic and AI-crawler-access checks.
---

# SEO content

## Overview

A content pipeline for one site: pick a brief from the content log, check the live SERP within a search budget, gather primary sources, write a publish-ready draft in the site's CMS format, validate it mechanically, and hand it to the owner. Agents never publish.

**Core principle:** everything brand-specific (facts, banned phrases, CMS fields, locale, categories) lives in the project's `seo.config.yaml` and `facts.md`, and the scripts enforce it. A draft that fails `check_draft.py` or states a fact not in `facts.md` is not ready.

Scripts are in this skill's base directory: `python3 <skill-dir>/scripts/<name>.py`, run from the project root (they find `seo.config.yaml` there or in `docs/seo/`). They need `pyyaml`; export also `openpyxl`; GSC also `google-auth requests`.

Reply to the owner in their language; write content in the config's `language`.

## First time on a site: set up

If the project has no `seo.config.yaml`, create it from `examples/brightline/seo.config.yaml` together with the owner, plus these files (formats in the same example):

| File | What | Who fills it |
|------|------|--------------|
| `seo.config.yaml` | site, locale, CMS format, brand rules (`forbidden`), expert-review topics, export columns, intent patterns | you, owner confirms |
| `docs/seo/facts.md` | the **only** company facts a draft may state | owner |
| `docs/seo/keyword-map.md` | briefs: primary + secondary queries, PAA questions, angle | you, from keyword research |
| `docs/seo/content-log.md` | one row per piece with status, plus the "Already live" link list | you |

Ask the owner for anything you'd otherwise guess: facts, claims that must never appear, competitor names, the CMS's allowed HTML.

## Hard rules (a draft that breaks one is not ready)

1. **No invented facts.** Company facts come only from `facts.md`. Anything else about the company needs the owner.
2. **No promises the business can't back:** guarantees, returns, superlatives, forecasts. Put the exact phrases in `forbidden`.
3. **Primary sources for every legal, tax, medical, financial or numeric claim** (statutes, regulators, official statistics, manufacturer docs). List them in frontmatter `sources` and in the body's sources section. Date anything that changes ("as of 2026").
4. **Expert review:** set `needs_expert_review: true` for law, tax, health, safety or money topics. The config's `draft.expert_review_topics` patterns are a floor the validator enforces, not the whole rule: when in doubt, set it.
5. **Original writing.** Read competitors for coverage gaps only; never copy or closely paraphrase; quote at most a short phrase.
6. **One page per query.** Before a new piece, check the content log and live list: if a live page already targets the primary query, refresh it instead.

## Workflow for one article

1. **Claim.** In `content-log.md` take the highest `todo` row (or the one named), set `drafting` and today's date (`date` is always the day of the last status change). Save before anything else. Change no other row: if the log looks stale (a draft file already exists for a `todo` row, a row says `drafting` with no draft), tell the owner instead of fixing it yourself. An existing draft for your row is resumed or refreshed, never silently overwritten.
2. **Brief.** Read the row's brief in `keyword-map.md`.
3. **SERP check**, within budget: `serp_run.py --quota` first. Then at most `serp.max_per_article` searches (primary + up to 2 secondaries) via `serp_run.py <workdir> <N>` with `serp_targets.txt`. It caches answers, prints the top results and People-Also-Ask, and refuses to dip into the monthly rank-check reserve. Note what the top 3 cover and miss and whether portals or marketplaces dominate. Quota short or no key → use cached or older SERP data and say so in `notes` and `owner_review`; never fill a sources list or SERP notes with placeholders.
4. **Facts.** Collect a primary source for every claim of rule 3.
5. **Write** `<paths.drafts>/<slug>.md` (example: `examples/brightline/docs/seo/drafts/e-bike-battery-life.md`):
   - Frontmatter: `title` (the H1), `seo_title` (query first, within `seo_title_max`), `slug`, `excerpt` (= meta description, within `draft.excerpt`, contains the query and a reason to click), `category`, `cover_image_alt`, `reading_time_minutes`, `needs_expert_review`, `primary_query`, `secondary_queries`, `sources`, `internal_links`, `notes` (SERP findings), `owner_review` (one line per point a human must check).
   - Body: the HTML the CMS stores, only `draft.allowed_tags`, absolute links, no `<h1>`.
   - Shape: answer the query in the first 2–3 sentences; 3–7 `<h2>` sections; short paragraphs, lists where readers scan; an FAQ section answering 4–6 PAA questions in 2–4 sentences each; the sources section last.
   - Internal links (2–5): at least one to a money/listing/product page, one or two to related live guides. Only pages in the sitemap or the log's "Already live" list; never unpublished drafts.
   - One soft call to action near the end, built from `facts.md`.
   - Voice: plain, calm, practical; every risk point ends with what the reader can check themselves.
6. **Validate:** `check_draft.py <draft> --sitemap`. Fix every ERROR, weigh every WARN, then re-read the draft once against the Hard rules (the script can't judge facts).
7. **Hand off.** Log row → `draft-ready`, or `expert-review` if flagged. Tell the owner: slug, primary query and volume, what it covers that the top results miss, the sources, the review flag. For a batch: `export_batch.py <outdir> <slugs…>` → an xlsx (Posts in CMS field order, Review, Sources) + `posts.json`. When the owner says a piece is live, check the URL returns 200, then set `published` with the URL.

## Parallel batch ("write these 5")

1. Claim all rows yourself first, in one edit of the log.
2. Write one shared brief file (scratch) with the workflow pointers and rules; dispatch one background agent per article. Each prompt names its row, slug and primary query, and **an explicit scope boundary** against its siblings ("X owns the definition; Y owns how to buy") and against overlapping live posts (read, differentiate, link).
3. Tell agents: don't re-claim; change only their own log row; link no sibling drafts; share the SERP quota (give each its search allowance); keep facts consistent with already-reviewed drafts.
4. When all report: read every draft, enforce `needs_expert_review` on flagged topics, run the validator on each, collect `owner_review` points, export the batch.
5. Findings about **live** posts (outdated rules, broken links) go to a "Live refreshes" section of the log; edit live posts only when the owner asks.

## Keyword research (when building or extending the keyword map)

1. Search Console: `gsc_pull.py <workdir>` (property from config, read-only credentials).
2. Keyword Planner: export keyword ideas as CSV into `<workdir>/kp/` (read-only use of the owner's account; never touch campaigns or billing).
3. `kp_merge.py <workdir>` → `kw_all.csv` with volume, competition, intent (from `intents`) and your current GSC position; prints the top keywords per intent.
4. Turn the best opportunities into briefs (high volume, weak SERP, matching intent, not yet ranking) and rows in the content log.

## Monthly measurement

1. **Traffic:** `gsc_pull.py` and compare clicks/impressions for target intents with the last month.
2. **Ranks:** up to `serp.reserve_for_rank_check` searches for the top targets (`--use-reserve`), appended to `paths.rank_log` as `date,query,position,top3_domains`.
3. **Crawler access:** `crawler_check.py` — Googlebot, bingbot and the AI crawlers (OAI-SearchBot, GPTBot, ClaudeBot, PerplexityBot) should all get 200. A 403 names the likely blocker (e.g. Cloudflare bot rules); the owner fixes it.
4. **Report:** a short summary in the owner's language: what moved, what stalls, the next 3 pieces or refreshes. Mark stalled published pieces `refresh` in the log.

## Out of scope (needs a plan and the owner's OK)

Site code (templates, programmatic pages, tools, redirects, schema markup in code), publishing, and any change to accounts.
