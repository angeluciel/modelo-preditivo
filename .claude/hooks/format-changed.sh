#!/usr/bin/env bash
# PostToolUse (Edit|Write|MultiEdit): format the edited Python file with ruff. Never blocks.

command -v jq >/dev/null 2>&1 || exit 0
command -v uv >/dev/null 2>&1 || exit 0
file=$(jq -r '.tool_input.file_path // empty')
{ [ -z "$file" ] || [ ! -f "$file" ]; } && exit 0
cd "$CLAUDE_PROJECT_DIR" || exit 0

case "$file" in
"$CLAUDE_PROJECT_DIR"/*) ;;
/*) exit 0 ;;
esac

case "$file" in
*.py) uv run ruff format "$file" >/dev/null 2>&1 ;;
esac
exit 0
