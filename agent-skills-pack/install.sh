#!/usr/bin/env bash
# Install the skills into a project or your user profile for Claude Code, Codex, Antigravity, and Grok Build.
# Usage:
#   ./install.sh project [/path/to/project]   # copies into <project>/.claude/skills and <project>/.agents/skills (+ AGENTS.md/CLAUDE.md if absent)
#   ./install.sh user                          # copies into ~/.claude/skills, ~/.agents/skills, ~/.gemini/config/skills (Antigravity), ~/.grok/skills
#   ./install.sh project /path --link          # symlink instead of copy (keeps one source of truth)
# Re-running overwrites the four skill folders only.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="${1:-}"; TARGET="${2:-$PWD}"; LINK=false
for a in "$@"; do [ "$a" = "--link" ] && LINK=true; done
[ "$TARGET" = "--link" ] && TARGET="$PWD"
SKILLS=(designing-ui-ux securing-web-apps securing-android-apps building-secure-fullstack-apps)

place() { # $1 dest dir
  mkdir -p "$1"
  for s in "${SKILLS[@]}"; do
    rm -rf "${1:?}/$s"
    if $LINK; then ln -s "$HERE/skills/$s" "$1/$s"; else cp -R "$HERE/skills/$s" "$1/$s"; fi
  done
  echo "  -> $1"
}

case "$MODE" in
  project)
    echo "Installing skills into project: $TARGET"
    place "$TARGET/.claude/skills"   # Claude Code (also scanned by Grok Build)
    place "$TARGET/.agents/skills"   # Codex, Antigravity, Grok Build
    for f in AGENTS.md CLAUDE.md GEMINI.md; do
      if [ ! -e "$TARGET/$f" ]; then cp "$HERE/$f" "$TARGET/$f"; echo "  + $f"; else echo "  = $f exists, left unchanged (merge manually)"; fi
    done
    ;;
  user)
    echo "Installing skills for your user profile"
    place "$HOME/.claude/skills"
    place "$HOME/.agents/skills"
    place "$HOME/.gemini/config/skills"
    place "$HOME/.grok/skills"
    ;;
  *)
    sed -n '2,8p' "$0"; exit 1 ;;
esac
echo "Done. Restart your agent session so it rescans skills."
