#!/bin/sh
# Inspect adapter references without executing hosts or reading credentials.
set -eu
root=$(CDPATH='' cd "$(dirname "$0")/.." && pwd -P)
failed=0
checked=0
hosts="$*"
for host in "$@"; do
    case "$host" in
        Codex|Claude|Gemini|Antigravity|Grok|Copilot) ;;
        *) echo "Unknown host: $host" >&2; exit 2 ;;
    esac
done
for file in AGENTS.md PERSONAL.md DEVICE.md; do
    [ "$file" = AGENTS.md ] || [ -e "$root/$file" ] || continue
    if [ ! -s "$root/$file" ] || [ ! -r "$root/$file" ]; then
        printf 'Missing or unreadable: %s\n' "$file" >&2
        failed=1
    fi
done

check_host() {
    case " $hosts " in
        "  ") [ -d "$1" ] || return 0 ;;
        *" $3 "*) ;;
        *) return 0 ;;
    esac
    checked=$((checked + 1))
    file="$1/$2"
    if [ -r "$file" ] && [ -f "$file" ] &&
        { [ "$file" -ef "$root/AGENTS.md" ] || grep -Fq '~/.agents/AGENTS.md' "$file"; } &&
        { [ ! -f "$root/PERSONAL.md" ] || grep -Fq '~/.agents/PERSONAL.md' "$file" || grep -Fq 'PERSONAL.md' "$root/AGENTS.md"; }; then
        printf 'References present: %s\n' "$2 ($3)"
    else
        printf 'Check adapter: %s (%s)\n' "$2" "$3" >&2
        failed=1
    fi
}

codex=${CODEX_HOME:-"$HOME/.codex"}
if [ -s "$codex/AGENTS.override.md" ]; then
    check_host "$codex" AGENTS.override.md Codex
else
    check_host "$codex" AGENTS.md Codex
fi
check_host "${CLAUDE_CONFIG_DIR:-"$HOME/.claude"}" CLAUDE.md Claude
check_host "$HOME/.gemini" GEMINI.md Gemini
check_host "$HOME/.gemini/config" GEMINI.md Antigravity
check_host "$HOME/.grok" AGENTS.md Grok
check_host "$HOME/.copilot" copilot-instructions.md Copilot
if [ "$checked" -eq 0 ]; then
    echo 'No supported host directories found.' >&2
    exit 1
fi
exit "$failed"
