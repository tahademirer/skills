# skills

[Claude Code](https://claude.com/claude-code) plugins by Taha Demirer, in one marketplace.

| Plugin | Skill | Use it when |
|--------|-------|-------------|
| **plan-runner** | [`live-plan-progress`](plugins/plan-runner/skills/live-plan-progress/SKILL.md) | You execute a plan and want to watch it live: a claude.ai artifact where each lane is a line of stations coloured by status (waiting, running, in review, done, blocked) that updates instantly as the agent works. |
| | [`parallel-plan-execution`](plugins/plan-runner/skills/parallel-plan-execution/SKILL.md) | A plan has tasks or phases that don't depend on each other: it groups them into waves, runs each wave's implementers in parallel git worktrees with isolated test resources, reviews every task and merges wave by wave. |
| **seo-content** | [`seo-content`](plugins/seo-content/skills/seo-content/SKILL.md) | You write or measure SEO content for a site: briefs from a keyword map, SERP checks within a search budget, sourced drafts in your CMS format checked by a config-driven validator, parallel batches, review exports, keyword research, monthly rank/traffic/AI-crawler checks. |
| **codebase-scout** | [`bug-hunting`](plugins/codebase-scout/skills/bug-hunting/SKILL.md) | You want a whole app or monorepo swept for bugs and risks: parallel agents per unit, every critical finding checked at its line, and a claude.ai report page: a unit × severity triage matrix, a fix order and a card per finding. |
| | [`potential-discovery`](plugins/codebase-scout/skills/potential-discovery/SKILL.md) | You want to know what to build next: quick-win features grounded in data, endpoints and events the code already has, on a report page with a unit × effort matrix and a suggested order. |

plan-runner works with plans in the [superpowers](https://github.com/obra/superpowers) `writing-plans` format (`### Task N: name`, top-level `- [ ]` steps, `Files:` / `Interfaces:` blocks) and builds on its `subagent-driven-development` skill.

## Install

In Claude Code, add the marketplace once, then install the plugins you want:

```
/plugin marketplace add tahademirer/skills
/plugin install plan-runner@tahademirer
/plugin install seo-content@tahademirer
/plugin install codebase-scout@tahademirer
```

On Claude Code 2.1.275 or later each install is one step:

```
/plugin install plan-runner --marketplace tahademirer/skills
```

Skills show up as `<plugin>:<skill>`, e.g. `plan-runner:live-plan-progress`. Update with `/plugin marketplace update tahademirer`.

## Requirements

- `python3`
- **plan-runner**: git and the superpowers plugin; for `live-plan-progress` the claude.ai artifacts MCP server (`claude-artifacts`). Viewers must be signed in to Claude to see live data.
- **codebase-scout**: the claude.ai artifacts MCP server (`claude-artifacts`) to publish the report; without it the page is written to disk.
- **seo-content**: `pip install pyyaml openpyxl` (and `google-auth requests` for Search Console). Optional: a SerpApi key in `$SERPAPI_KEY` or `~/.config/seo/serpapi.env`. Each site needs a `seo.config.yaml`; start from [the example](plugins/seo-content/skills/seo-content/examples/brightline/seo.config.yaml).

## Layout

```
.claude-plugin/marketplace.json      the marketplace (lists the plugins)
plugins/<plugin>/.claude-plugin/     the plugin manifest
plugins/<plugin>/skills/<skill>/     SKILL.md, scripts/, examples/
```
