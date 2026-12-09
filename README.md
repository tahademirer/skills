# claude-skills

Personal [Claude Code](https://claude.com/claude-code) skills for running implementation plans.

| Skill | Use it when |
|-------|-------------|
| [`live-plan-progress`](skills/live-plan-progress/SKILL.md) | You execute a checkbox implementation plan and want a live claude.ai artifact (status board) that updates as tasks start, finish or get blocked. |

The skills assume plans in the [superpowers](https://github.com/obra/superpowers) `writing-plans` format: `### Task N: name` headings with top-level `- [ ]` steps.

## Install

Symlink each skill into your personal skills directory:

```bash
git clone https://github.com/tahademirer/claude-skills.git ~/development/claude-skills
mkdir -p ~/.claude/skills
for s in ~/development/claude-skills/skills/*/; do ln -sfn "$s" ~/.claude/skills/"$(basename "$s")"; done
```

Start a new Claude Code session; the skills appear in the skill list. `git pull` updates them in place.

## Requirements

- `live-plan-progress`: the `claude-artifacts` MCP server (claude.ai artifacts) and `python3`.

## Layout

```
skills/<name>/SKILL.md     the skill (frontmatter + instructions)
skills/<name>/scripts/     helper scripts the skill calls
skills/<name>/examples/    sample inputs used for testing
```
