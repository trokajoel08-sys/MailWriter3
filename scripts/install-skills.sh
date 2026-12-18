#!/usr/bin/env bash
# Installa le skill di Claude Code usate per sviluppare MailWriter3.
# Le skill finiscono in .claude/skills/ (ignorata da git: si reinstallano con questo script).
#
#   ./scripts/install-skills.sh            # installa/aggiorna tutto nel progetto
#   ./scripts/install-skills.sh --user     # installa in ~/.claude/skills (tutti i progetti)
#
# claude-mem e' un plugin (hook + worker), non una semplice skill: viene registrato in
# .claude/settings.json come marketplace. Per completarne il setup sul tuo PC:
#   npx claude-mem install
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="$ROOT/.claude/skills"
[[ "${1:-}" == "--user" ]] && DEST="$HOME/.claude/skills"
CACHE="${SKILLS_CACHE:-$ROOT/.claude/.skills-src}"
mkdir -p "$DEST" "$CACHE"

fetch() { # fetch <owner/repo>
  local dir="$CACHE/$(basename "$1")"
  if [[ -d "$dir/.git" ]]; then git -C "$dir" pull -q --ff-only; else git clone -q --depth 1 "https://github.com/$1.git" "$dir"; fi
  echo "$dir"
}
link() { # link <src-dir> <name>
  rm -rf "${DEST:?}/$2"; cp -R "$1" "$DEST/$2"; echo "  ✓ $2"
}

echo "Installo skill in $DEST"
g=$(fetch Graphify-Labs/graphify);   link "$g/skills/graphify" graphify
t=$(fetch Leonxlnx/taste-skill);     link "$t/skills/taste-skill" design-taste-frontend
                                     link "$t/skills/taste-copywriting" taste-copywriting
i=$(fetch pbakaus/impeccable);       link "$i/.claude/skills/impeccable" impeccable
u=$(fetch heydamir/unslop);          link "$u/skills/unslop" unslop

# CLI di graphify (grafo del codice, estrazione AST senza LLM)
if command -v uv >/dev/null 2>&1; then uv tool install -q graphifyy || true
elif command -v pipx >/dev/null 2>&1; then pipx install graphifyy || true
else python3 -m pip install -q --user graphifyy 2>/dev/null || python3 -m pip install -q --break-system-packages graphifyy || true; fi

echo "Fatto. Riavvia Claude Code per caricare le skill."
echo "Per la memoria persistente (hook + worker) esegui una volta: npx claude-mem install"
