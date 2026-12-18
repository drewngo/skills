# skills

Skills I've written for [Claude Code](https://docs.claude.com/en/docs/claude-code/skills).

| Skill | What it does |
| --- | --- |
| [gemini-offload](skills/gemini-offload/SKILL.md) | Hands mechanical, low-risk tasks to Gemini (via the `agy` CLI) in its own git worktree, sandboxed with bwrap on Linux or Seatbelt on macOS, then reviews the result. |

## Install

```sh
git clone https://github.com/drewngo/skills ~/Codebase/skills
~/Codebase/skills/install.sh
```

Each skill is symlinked into `~/.claude/skills`, so `git pull` updates them in place. Re-run `install.sh` after a pull that adds or removes a skill; `install.sh --uninstall` removes the links.

## Adding a skill

Make `skills/<name>/SKILL.md` (plus any scripts or references next to it) and run `install.sh`.
