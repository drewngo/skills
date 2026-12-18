---
name: gemini-offload
description: Offload well-scoped, low-difficulty work to Gemini 4 Hydrogen (via the `agy` CLI on the user's Google AI Pro plan) running in its own git worktree, to save Claude usage. Use proactively, without being asked, when a task or subtask is mechanical or bulky rather than hard: boilerplate, scaffolding, test stubs, repetitive edits across many files, renames, docstrings/docs, simple scripts, format conversions, log or file summarization, first-pass research. Also use when the user says to offload, delegate, or "send it to Gemini". Do not offload architecture decisions, subtle debugging, security-sensitive or data-destructive work, or anything where a wrong answer is costly and hard to check.
---

# Offloading to Gemini

The script `scripts/gemini-offload` (next to this file) runs `agy` headless on a fresh branch `gemini/<name>` in its own worktree under `~/.cache/gemini-offload/<repo>/<name>`, commits whatever Gemini leaves, and prints a JSON report. Always go through the script, never call `agy` directly, so the worktree isolation always holds.

## Decide

Offload when the task is clearly specified, cheap to verify, and would cost meaningful Claude effort. Keep it yourself when it needs judgment you'd then have to re-derive to check, or when it's small enough that writing the brief costs as much as doing it.

Effort levels (model `gemini-4-hydrogen-<effort>`):
- `low`: trivial, mechanical (renames, boilerplate, summaries)
- `medium` (default): ordinary small features, tests, docs
- `high` / `xhigh`: larger but still well-specified tasks; check `agy usage` first if you're running many

## Brief

Gemini starts cold. Write the prompt as a self-contained brief: goal, exact files/paths (relative to the repo root), constraints and conventions to follow, how to verify (test command), and what "done" means. Pass it on stdin with a heredoc so quoting is safe.

## Run

From inside the repo:

```bash
~/.claude/skills/gemini-offload/scripts/gemini-offload run -e medium -n <short-name> -t 20m <<'EOF'
<brief>
EOF
```

- Run with `run_in_background: true` for anything nontrivial, and keep working; independent tasks can run in parallel, each with its own name.
- Inside herdr (`HERDR_ENV=1`), each run opens its own pane (first to the right of yours, later ones stacked below it) showing a live log of Gemini's commands, file writes and reply, and reports working/idle to herdr as agent `gemini-<name>`. The script still blocks until Gemini finishes and prints the same JSON report. `clean` closes the pane. Pass `-H` to skip the pane for a run. If the user closes the pane mid-run, the report comes back as a failure.
- `-s '<json schema>'` makes the final response structured, for research/extraction tasks.
- `list` shows open Gemini worktrees; `clean <name>` removes one (`clean <name> -f` if its branch is unmerged).

## Review, always

Gemini's output is a draft, not a result. From the JSON report:
1. If `MAIN_CHECKOUT_CHANGED` is true, stop and tell the user: Gemini wrote outside its worktree (only possible when `confined` is false). Inspect `git status` before anything else.
2. If `status` isn't `SUCCESS` or `denied_actions` is non-empty, read `stderr_log`; the work may be partial.
3. Review the actual diff, not just Gemini's summary: `git diff <base> gemini/<name>`. Check for junk files (caches, build output), scope creep, and claims of verification that didn't happen. Re-run the tests yourself.
4. Bring it in with `git merge --squash gemini/<name>` or cherry-pick specific commits, fixing what's wrong; or discard it. Then `clean <name>` (with `-f` after a squash merge).

Tell the user briefly what you offloaded and what you changed in review.

## Isolation caveat

`bwrap` is installed, so `agy` runs inside it (`confined: true`). Writable: the worktree, the repo's `.git` (minus `hooks/`, `config`, `info/`, which are read-only) and `~/.gemini` (minus its hooks, MCP config and settings). `/tmp` and `~/.cache` are throwaway copies; everything else is read-only. Network is open. Remaining gaps: Gemini could still move other branches' refs in `.git` (the report only catches changes to the checked-out branch), so glance at `git branch -v` if a report looks odd. If `confined` is ever false (no `bwrap`), `agy --mode auto` can write anywhere, so tell the user.
