#!/usr/bin/env bash
# Sao lưu logic DB bằng pg_dump (custom format). Dùng: ./backup/backup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
TS=$(date +%Y%m%dT%H%M%S)
OUT="backup/dumps/registration-$TS.dump"
docker compose exec -T postgres pg_dump -U postgres -Fc registration > "$OUT"
echo "$(date -u +%FT%TZ) backup ok: $OUT ($(wc -c < "$OUT") bytes)"
