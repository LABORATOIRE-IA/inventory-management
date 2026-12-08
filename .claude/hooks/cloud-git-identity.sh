#!/bin/bash
# Hook SessionStart : en session Claude Code cloud (claude.ai/code), signe les commits
# LABORATOIRE-IA au lieu de « Claude <noreply@anthropic.com> ». Inactif sur un poste local
# (CLAUDE_CODE_REMOTE absent) : là, ~/.gitconfig choisit l'identité selon le remote.
# Les variables GIT_* priment sur toute config git (globale, locale, `git -c`).
[ "$CLAUDE_CODE_REMOTE" = "true" ] || exit 0
[ -n "$CLAUDE_ENV_FILE" ] || exit 0
cat >> "$CLAUDE_ENV_FILE" <<'ENV'
export GIT_AUTHOR_NAME=LABORATOIRE-IA
export GIT_AUTHOR_EMAIL=267609429+LABORATOIRE-IA@users.noreply.github.com
export GIT_COMMITTER_NAME=LABORATOIRE-IA
export GIT_COMMITTER_EMAIL=267609429+LABORATOIRE-IA@users.noreply.github.com
ENV
exit 0
