# skills

[Claude Code](https://claude.com/claude-code) plugins by Taha Demirer, in one marketplace.

| Plugin | Skill | Use it when |
|--------|-------|-------------|
| **plan-runner** | [`live-plan-progress`](plugins/plan-runner/skills/live-plan-progress/SKILL.md) | You execute a plan and want to watch it live: a claude.ai artifact where each lane is a line of stations coloured by status (waiting, running, in review, done, blocked) that updates instantly as the agent works. |
| | [`parallel-plan-execution`](plugins/plan-runner/skills/parallel-plan-execution/SKILL.md) | A plan has tasks or phases that don't depend on each other: it groups them into waves, runs each wave's implementers in parallel git worktrees with isolated test resources, reviews every task and merges wave by wave. |
| **seo-content** | [`seo-content`](plugins/seo-content/skills/seo-content/SKILL.md) | You write or measure SEO content for a site: briefs from a keyword map, SERP checks within a search budget, sourced drafts in your CMS format checked by a config-driven validator, parallel batches, review exports, keyword research, monthly rank/traffic/AI-crawler checks. |

plan-runner works with plans in the [superpowers](https://github.com/obra/superpowers) `writing-plans` format (`### Task N: name`, top-level `- [ ]` steps, `Files:` / `Interfaces:` blocks) and builds on its `subagent-driven-development` skill.

## Install

In Claude Code, add the marketplace once, then install the plugins you want:

```
/plugin marketplace add tahademirer/skills
/plugin install plan-runner@tahademirer
/plugin install seo-content@tahademirer
```

On Claude Code 2.1.275 or later each install is one step:

```
/plugin install plan-runner --marketplace tahademirer/skills
```

Skills show up as `<plugin>:<skill>`, e.g. `plan-runner:live-plan-progress`. Update with `/plugin marketplace update tahademirer`.

## Requirements

- `python3`
- **plan-runner**: git and the superpowers plugin; for `live-plan-progress` the claude.ai artifacts MCP server (`claude-artifacts`). Viewers must be signed in to Claude to see live data.
- **seo-content**: `pip install pyyaml openpyxl` (and `google-auth requests` for Search Console). Optional: a SerpApi key in `$SERPAPI_KEY` or `~/.config/seo/serpapi.env`. Each site needs a `seo.config.yaml`; start from [the example](plugins/seo-content/skills/seo-content/examples/brightline/seo.config.yaml).

## Layout

```
.claude-plugin/marketplace.json      the marketplace (lists the plugins)
plugins/<plugin>/.claude-plugin/     the plugin manifest
plugins/<plugin>/skills/<skill>/     SKILL.md, scripts/, examples/
```
