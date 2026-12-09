#!/bin/bash
# Usage: optimize-svg.sh [base-ref], or optimize-svg.sh --files <svg>... Rewrites SVGs in place with SVGO.
set -o pipefail

here=$(cd "$(dirname "$0")" && pwd)
root=$(git rev-parse --show-toplevel 2>/dev/null)
files=()

if [ "$1" = --files ]; then
    shift
    files=("$@")
else
    [ -n "$root" ] || { echo "Not inside a git repository." >&2; exit 1; }
    cd "$root" || exit 1
    if [ $# -gt 0 ]; then
        base=$(git merge-base "$1" HEAD 2>/dev/null) || { echo "Can't find a merge-base with $1." >&2; exit 1; }
    elif git rev-parse --verify -q HEAD >/dev/null; then
        base=HEAD
    else
        base=4b825dc642cb6eb9a060e54bf8d69288fbee4904
    fi
    while IFS= read -r -d '' f; do
        case "$f" in
            *.min.svg | node_modules/* | */node_modules/* | vendor/* | */vendor/* | dist/* | */dist/* | pub/static/* | generated/*) ;;
            *) [ -f "$f" ] && files+=("$f") ;;
        esac
    done < <(git diff -z --name-only --no-renames --diff-filter=AM "$base" -- ':(icase)*.svg'
             git ls-files -z --others --exclude-standard -- ':(icase)*.svg')
fi

[ ${#files[@]} -gt 0 ] || { echo "No SVGs in this change."; exit 0; }

config=$here/svgo.config.mjs
svgo=
for c in svgo.config.mjs svgo.config.js svgo.config.cjs; do
    if [ -n "$root" ] && [ -f "$root/$c" ]; then
        config=$root/$c
        [ -x "$root/node_modules/.bin/svgo" ] && svgo=$root/node_modules/.bin/svgo
        break
    fi
done
[ -n "$svgo" ] || svgo=$(command -v svgo)
[ -n "$svgo" ] || svgo=$(npx --yes -p svgo@4 -c 'command -v svgo' 2>/dev/null)
[ -x "$svgo" ] || { echo "Couldn't find SVGO. Install it with 'brew install svgo' or 'npm install -g svgo'." >&2; exit 1; }

markers=('viewBox=' '<title' '<symbol' '(^|[[:space:]])id=' '(^|[[:space:]])role=' '(^|[[:space:]])aria-[a-z]+=')
names=(viewBox '<title>' '<symbol>' id role 'aria-*')
count() { grep -oE -- "$1" "$2" | wc -l; }

tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
optimized=0
saved=0

for f in "${files[@]}"; do
    if grep -qE '\{\{|\{%|<\?php|<\?=' "$f"; then
        echo "skipped   $f: has template tags"
        continue
    fi
    if ! err=$("$svgo" --config "$config" --quiet --final-newline -i "$f" -o "$tmp/out.svg" 2>&1); then
        echo "failed    $f: $(printf '%s\n' "$err" | head -1)"
        continue
    fi
    lost=
    for i in "${!markers[@]}"; do
        if [ $(( $(count "${markers[$i]}" "$tmp/out.svg") )) -lt $(( $(count "${markers[$i]}" "$f") )) ]; then
            lost="$lost ${names[$i]}"
        fi
    done
    if [ -n "$lost" ]; then
        echo "kept      $f: SVGO dropped$lost, so the original stays"
        continue
    fi
    before=$(( $(wc -c < "$f") ))
    after=$(( $(wc -c < "$tmp/out.svg") ))
    if [ "$after" -ge "$before" ]; then
        echo "unchanged $f: already optimized"
        continue
    fi
    staged=
    # git exits 1 for staged changes and 128 for a file outside this repo, like a scratchpad copy.
    [ -n "$root" ] && { git diff --cached --quiet -- "$f" 2>/dev/null; [ $? -eq 1 ]; } && staged=1
    cp "$tmp/out.svg" "$f"
    [ -n "$staged" ] && git add -- "$f"
    echo "optimized $f: $before -> $after bytes (-$(( (before - after) * 100 / before ))%)"
    optimized=$((optimized + 1))
    saved=$((saved + before - after))
done

echo "Optimized $optimized of ${#files[@]} SVGs, saving $saved bytes."
