#!/usr/bin/env bash
# Usage: [WORK_EMAIL_DOMAIN=<domain>] list-docs.sh [base]. A base adds READMEs of touched directories.
set -eo pipefail

root=$(git rev-parse --show-toplevel)
cd "$root"
base=${1:-}
parent=$(dirname "$root")
own_parent=''
if [ "$(basename "$root")" = src ] && [ "$parent" != "$HOME" ]; then own_parent=1; fi

boost=''
if [ -f boost.json ] && command -v jq >/dev/null; then
  boost=$(jq -r '.skills[]? | ".claude/skills/" + . + "/"' boost.json)
fi

docs=$(
  {
    git ls-files -- '*CLAUDE.md' '*AGENTS.md' 'README*' 'CONTRIBUTING*' 'docs/*.md' \
      '.claude/skills/*.md' '.claude/agents/*.md' '.claude/commands/*.md' '.claude/rules/*.md'
    if [ -n "$base" ]; then
      git diff --name-only "$base" | while IFS= read -r f; do
        d=$(dirname "$f")
        while [ "$d" != . ]; do
          if [ -f "$d/README.md" ]; then printf '%s\n' "$d/README.md"; fi
          d=$(dirname "$d")
        done
      done
    fi
  } | sort -u | { grep -vE '(^|/)(vendor|node_modules|bower_components)/' || true; } |
    if [ -n "$boost" ]; then grep -vF "$boost" || true; else cat; fi |
    while IFS= read -r f; do
      case "$f" in
        .claude/rules/*) if grep -q '<laravel-boost-guidelines>' "$f" 2>/dev/null; then continue; fi ;;
      esac
      printf '%s\n' "$f"
    done

  if [ -f CLAUDE.local.md ]; then
    if git ls-files --error-unmatch CLAUDE.local.md >/dev/null 2>&1; then echo CLAUDE.local.md; else echo 'CLAUDE.local.md (untracked)'; fi
  fi

  if [ -n "$own_parent" ] && [ -f "$parent/CLAUDE.md" ]; then printf '%s (outside the repo)\n' "$parent/CLAUDE.md"; fi
)

[ -n "$docs" ] || exit 0
printf '%s\n' "$docs"

domain=$(printf '%s' "${WORK_EMAIL_DOMAIN:-}" | tr '[:upper:]' '[:lower:]')
domain=${domain#@}
email=$(git config user.email | tr '[:upper:]' '[:lower:]' || true)
if [ -n "$domain" ] && [ "${email##*@}" = "$domain" ] && [ ! -f shopify.theme.toml ] && [ ! -f layout/theme.liquid ]; then
  notes=CLAUDE.local.md
  if [ -n "$own_parent" ]; then notes="$parent/CLAUDE.md"; fi
  if [ -f "$notes" ]; then missing=''; else missing=", doesn't exist yet"; fi
  printf '\nLocal setup notes: %s (untracked%s)\n' "$notes" "$missing"
fi
