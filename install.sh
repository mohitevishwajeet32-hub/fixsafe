#!/usr/bin/env sh
# Copies the skill to where AI coding tools look for it. No downloads, no admin rights.
#   ./install.sh                         for all your projects
#   ./install.sh /path/project           for one project
#   ./install.sh /path/project --rules   also add the editing rules to that project
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
base="${1:-$HOME}"
rules="${2:-}"
[ -d "$base" ] || { echo "Folder not found: $base" >&2; exit 1; }
case "$rules" in ""|--rules) ;; *) echo "Unknown option: $rules" >&2; exit 1 ;; esac
for dir in .agents .claude; do
  mkdir -p "$base/$dir/skills"
  dest="$base/$dir/skills/fixsafe"
  rm -rf "$dest"
  cp -R "$here/skills/fixsafe" "$dest"
  echo "Installed: $dest"
  # Version 1.1 had a separate clean-edit skill. It is now part of this one.
  if [ -f "$base/$dir/skills/clean-edit/scripts/find_copies.py" ]; then
    rm -rf "$base/$dir/skills/clean-edit"
  fi
  # Before version 2.2 the skill was called app-security-guard.
  if [ -f "$base/$dir/skills/app-security-guard/scripts/quick_scan.py" ]; then
    rm -rf "$base/$dir/skills/app-security-guard"
  fi
done
if [ "$rules" = "--rules" ]; then
  for name in AGENTS.md CLAUDE.md GEMINI.md; do
    file="$base/$name"
    if [ -f "$file" ] && grep -q "clean-edit:start" "$file"; then
      echo "Rules already in: $file"
    else
      if [ -s "$file" ]; then printf '\n' >> "$file"; fi
      cat "$here/rules/clean-edit.md" >> "$file"
      echo "Rules added to: $file"
    fi
  done
fi
echo "Done. Restart your AI tool."
