# claude-skills

[Claude Code](https://claude.com/claude-code) skills for running implementation plans with agents, packaged as the **plan-runner** plugin.

| Skill | Use it when |
|-------|-------------|
| [`live-plan-progress`](skills/live-plan-progress/SKILL.md) | You execute a plan and want to watch it live: a claude.ai artifact where each lane is a line of stations coloured by status (waiting, running, in review, done, blocked) that updates instantly as the agent works. |
| [`parallel-plan-execution`](skills/parallel-plan-execution/SKILL.md) | A plan has tasks or phases that don't depend on each other: it groups them into waves, runs each wave's implementers in parallel git worktrees with isolated test resources, reviews every task and merges wave by wave. |

They work with plans in the [superpowers](https://github.com/obra/superpowers) `writing-plans` format (`### Task N: name`, top-level `- [ ]` steps, `Files:` / `Interfaces:` blocks) and build on its `subagent-driven-development` skill.

## Install

In Claude Code:

```
/plugin marketplace add tahademirer/claude-skills
/plugin install plan-runner@tahademirer
```

On Claude Code 2.1.275 or later this is one step:

```
/plugin install plan-runner --marketplace tahademirer/claude-skills
```

The skills then show up as `plan-runner:live-plan-progress` and `plan-runner:parallel-plan-execution`. Update with `/plugin marketplace update tahademirer`.

## Requirements

- `python3` (scripts use the standard library only)
- `live-plan-progress`: the claude.ai artifacts MCP server (`claude-artifacts`); viewers must be signed in to Claude to see live data
- `parallel-plan-execution`: git, and the superpowers plugin for the implementer/reviewer templates

## Layout

```
.claude-plugin/            plugin + marketplace manifests
skills/<name>/SKILL.md     the skill
skills/<name>/scripts/     helper scripts it runs
skills/<name>/examples/    sample plans used to test it
```
