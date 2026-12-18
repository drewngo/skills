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
1. If `MAIN_CHECKOUT_CHANGED` is true, stop and tell the user: the main checkout changed during an unconfined run, so Gemini may have written outside its worktree. Inspect `git status` before anything else. (Confined runs skip this check: Gemini can't change the main checkout there.)
2. If `status` isn't `SUCCESS` or `denied_actions` is non-empty, read `stderr_log`; the work may be partial.
3. Review the actual diff, not just Gemini's summary: `git diff <base> gemini/<name>`. The script skips common caches (`__pycache__`, `node_modules`, `.venv`, `.DS_Store` and the like) when it commits leftovers, but Gemini may commit junk itself, so still check for caches and build output, scope creep, and claims of verification that didn't happen. Re-run the tests yourself.
4. Bring it in with `git merge --squash gemini/<name>` or cherry-pick specific commits, fixing what's wrong; or discard it. Then `clean <name>` (with `-f` after a squash merge).

Tell the user briefly what you offloaded and what you changed in review.

## Isolation caveat

`agy` runs inside an OS sandbox (`confined: true`): `bwrap` on Linux, Seatbelt (`sandbox-exec`) on macOS; `sandbox` in the report says which. Writable: the worktree, the repo's `.git` objects and worktree metadata, refs under `refs/heads/gemini/`, and agy's state in `~/.gemini`, except the parts holding code or config agy loads (`config/` with its hooks and hook scripts, `settings.json`, `bin/`, `builtin/`, `plugin_cli_shims/`, `sandbox/`). Read-only inside `.git`: `hooks/`, `config`, `info/`, `HEAD`, `index`, `packed-refs` and all other refs, so the main checkout and other branches can't change. Temp and cache dirs are private throwaways; everything else is read-only. Reads and network are open. Remaining gap: Gemini can touch other `gemini/*` branches, so keep parallel runs' results separate when reviewing.

If `confined` is ever false (neither sandbox available), `agy --mode auto` can write anywhere, so tell the user. The main-checkout check only works in that mode if nothing else changes the main checkout, so don't edit or commit there while an unconfined run is going: run it in the foreground or work elsewhere.
