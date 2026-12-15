#!/bin/sh
# Prepares the dependencies kept in named volumes on first use, then runs the requested command.
set -eu
cd /workspace
if [ ! -f package.json ] || [ ! -d site ]; then
  echo "Monte a pasta do repositório em /workspace (use docker compose na raiz do projeto)." >&2
  exit 2
fi
# trees/ and inbox/ hold family documents: owner-only, as npm run setup does on the host.
for folder in trees inbox; do
  if [ ! -L "$folder" ]; then mkdir -p "$folder" && chmod 700 "$folder"; fi
done
lock=site/package-lock.json
stamp=site/node_modules/.aidams-lock
if [ ! -f "$stamp" ] || ! cmp -s "$lock" "$stamp"; then
  echo "Instalando as dependências do site…"
  npm --prefix site ci --no-audit --no-fund
  cp "$lock" "$stamp"
fi
if [ ! -x .venv/bin/python ] || ! .venv/bin/python -c 'import pandas' 2>/dev/null; then
  echo "Preparando o Python dos relatórios…"
  python3 scripts/python_env.py --setup
fi
exec "$@"
