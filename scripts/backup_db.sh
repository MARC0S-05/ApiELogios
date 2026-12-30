#!/usr/bin/env bash
set -euo pipefail

ORIGEM="${DATABASE_PATH:-instance/elogios.db}"
DESTINO_DIR="${BACKUP_DIR:-backups}"
MANTER=7

if [ ! -f "$ORIGEM" ]; then
  echo "Banco não encontrado: $ORIGEM" >&2
  exit 1
fi

mkdir -p "$DESTINO_DIR"
DESTINO="$DESTINO_DIR/elogios-$(date +%F).db"

# Backup consistente via API de backup do sqlite3 (seguro com WAL ativo).
python3 - "$ORIGEM" "$DESTINO" <<'PY'
import sqlite3
import sys

origem, destino = sys.argv[1], sys.argv[2]
with sqlite3.connect(origem) as src, sqlite3.connect(destino) as dst:
    src.backup(dst)
PY

echo "Backup criado: $DESTINO"

# Rotação: mantém os últimos $MANTER backups.
find "$DESTINO_DIR" -maxdepth 1 -name 'elogios-*.db' -printf '%T@ %p\n' \
  | sort -rn | tail -n +$((MANTER + 1)) | cut -d' ' -f2- \
  | while IFS= read -r antigo; do
      rm -f "$antigo"
      echo "Removido backup antigo: $antigo"
    done
