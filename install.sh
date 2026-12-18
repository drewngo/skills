#!/usr/bin/env bash
# Link every skill in skills/ into Claude Code's user skills folder.
#
#   ./install.sh            link all skills (safe to re-run after a pull)
#   ./install.sh --uninstall remove the links this repo made
#
# Existing links are repointed here; a real folder with the same name is left
# alone. Links to skills that were deleted from this repo are removed.
set -euo pipefail

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
dest="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"
mkdir -p "$dest"

# Drop links that point into this repo (all of them when uninstalling, else
# only the ones whose skill is gone).
for link in "$dest"/*; do
  [ -L "$link" ] || continue
  target=$(readlink "$link")
  case $target in "$repo"/skills/*) ;; *) continue ;; esac
  if [ "${1:-}" = --uninstall ] || [ ! -f "$target/SKILL.md" ]; then
    rm "$link"; echo "removed  $(basename "$link")"
  fi
done
[ "${1:-}" = --uninstall ] && exit 0

for src in "$repo"/skills/*/; do
  src=${src%/}; name=$(basename "$src")
  [ -f "$src/SKILL.md" ] || continue
  link="$dest/$name"
  if [ -L "$link" ]; then
    [ "$(readlink "$link")" = "$src" ] && { echo "ok       $name"; continue; }
    rm "$link"
  elif [ -e "$link" ]; then
    echo "skipped  $name ($link is a real folder; move it away to install)" >&2
    continue
  fi
  ln -s "$src" "$link"; echo "linked   $name"
done
