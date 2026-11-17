#!/usr/bin/env bash
# Khôi phục dump vào DB mới registration_restore rồi so số dòng với DB gốc. Dùng: ./backup/restore.sh <file.dump>
set -euo pipefail
cd "$(dirname "$0")/.."
DUMP="${1:?usage: restore.sh <file.dump>}"
PSQL="docker compose exec -T postgres psql -U postgres -At"
$PSQL -d postgres -c "DROP DATABASE IF EXISTS registration_restore" >/dev/null
$PSQL -d postgres -c "CREATE DATABASE registration_restore" >/dev/null
docker compose exec -T postgres pg_restore -U postgres -d registration_restore --no-owner < "$DUMP"
for t in students courses registrations; do
  a=$($PSQL -d registration -c "SELECT count(*) FROM $t")
  b=$($PSQL -d registration_restore -c "SELECT count(*) FROM $t")
  echo "$(date -u +%FT%TZ) $t source=$a restored=$b $([ "$a" = "$b" ] && echo MATCH || echo MISMATCH)"
done
