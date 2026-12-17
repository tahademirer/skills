---
name: quick-wins
description: Use when the user asks for quick wins, low-hanging fruit or what could be built next in a project, what potential is sitting unused in the codebase, or asks for feature ideas grounded in the existing code ("hızlıca geliştirilebilecek feature'lar", "what can we ship this week", "untapped potential", "feature opportunities").
---

# Quick Wins

## Overview

A read-only sweep for features the codebase is one small step away from, ending in a published claude.ai report page: the conclusion first, a unit × effort matrix, a suggested order, and a card per idea.

**Core principle:** the best quick wins are already paid for: data the app fetches and drops, endpoints no screen calls, half-built flows, events it detects but never tells the user about. Every idea names the existing code it builds on, and you open that code before calling it cheap.

For bugs use `bug-hunting` (same plugin). When asked for both, run step 1 once and both fan-outs in the same message.

Publishing needs the `claude-artifacts` MCP tools (`guide`, `publish_files`). Without them, write `index.html` to the scratchpad, say it was not published, and give its path.

## Process

1. **Read-only, and collect what is already planned:** plans, specs, roadmap docs, issue links, project memory. Planned work goes in `known` (shown as "Already planned"), never pitched as a new idea.
2. **Map units** (apps, packages) and the product: who the users are, the core loop, what makes it come back (read the README / CLAUDE.md / app screens list).
3. **Fan out one `general-purpose` agent per unit, all in one message** (3 to 5), with the brief below.
4. **Ground each idea.** Open the code it builds on (the response field, the endpoint, the detected transition, the TODO). Base opened and confirmed → `verified: true`; not opened (an agent's claim only) → `verified: false`. Whatever it still needs that does not exist (a table, a dependency, a provider call) goes in `note` and counts in its effort.
5. **Estimate effort** for AI-assisted implementation, from what you opened: `quick` ≤ a few hours, `small` ≤ 1 day, `larger` 1–2 days. Anything bigger is not a quick win: split it into a first shippable slice or leave it out. Put the human estimate in `effort` ("~1 line", "~0.5 day").
6. **Order.** 2–4 steps in `order`: first what users will notice most for least effort, then what saves cost or unlocks other ideas. One line each on why.
7. **Write `findings.json`** with `"kind": "ideas"` in the scratchpad, in the user's language; ids `F1…` by effort then impact. Per idea: `what` (the feature as the user sees it), `scenario` (why it pays: retention, cost, revenue, emptiness), `fix` (what it builds on, with file refs in `where`). Example: `examples/findings.json`.
8. **Build and publish** with the shared builder:
   - `python3 <skill-dir>/../bug-hunting/scripts/build_report.py findings.json <scratch>/ideas`
   - `guide` (`intent: "other"`, then `topic: "pages"`) if not yet read this session; ignore suggested types
   - `publish_files`, `files: [{as: "index.html", path: <absolute>}]`, the printed title, `icon: "idea"`
9. **Reply** with the link and the top 3 ideas, one line each.

## Agent brief template

```
READ-ONLY product-potential sweep of <unit> in <repo path>. Do not edit or commit.
Product in one line: <who uses it and the core loop>. Already planned, do NOT propose: <list>.
Find features this code is one small step from, by these lenses: <pick from the table>.
For each idea: what the user would see, why it pays, the exact existing code it builds on (file:line,
endpoint, field), what is missing, effort estimate for AI-assisted work (≤ few hours / ≤ 1 day / 1–2 days), confidence.
Under ~700 words.
```

## Lenses

| Lens | Look for |
|------|----------|
| Data fetched and dropped | Provider/API response fields parsed or received but never stored or shown |
| Backend without a face | Endpoints, queries, stats functions no client calls |
| Detected, never told | Transitions the backend notices (state changes, thresholds, milestones) with no push, post or UI |
| Half-built | TODOs, feature flags off, dead buttons, stubbed handlers, empty states with no action |
| Loops | Something users do once that could bring them back (results, streaks, leaderboards, reminders) |
| Cost | Polling/caching tweaks that cut spend on paid APIs or infra |
| Share and growth | Things worth sharing that already render (cards, results) with no share action |

## Common mistakes

- **Generic ideas** ("add dark mode", "add analytics") not tied to code that exists. Each idea cites its base.
- **Pitching planned work** as new. Step 1.
- **Effort guessed from the title.** Open the code first; a "small" idea needing a new table is `larger`.
- **Twenty ideas.** 8–14 strong ones; the page is a shortlist, not a brainstorm.
- **Mixing in bugs.** A bug fix that is also a visible win may appear once as an idea with `note` pointing to the bug report.
