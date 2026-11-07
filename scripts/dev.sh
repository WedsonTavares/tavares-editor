#!/usr/bin/env bash
# Desenvolvimento no Linux: compila a tela, recompila a cada mudança e liga o servidor.
# Depois de mudar a tela, recarregue a página (F5). Passe --sem-janela para só ver o endereço.
set -euo pipefail
cd "$(dirname "$0")/.."
pnpm --dir tela build
pnpm --dir tela observar >/dev/null 2>&1 &
OBSERVADOR=$!
trap 'kill $OBSERVADOR 2>/dev/null || true' EXIT
.venv/bin/python -m servidor "$@"
