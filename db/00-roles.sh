#!/bin/sh
# Tạo role từ biến môi trường (chạy một lần khi volume pgdata còn trống, trước schema.sql).
set -e
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
  -v app_pw="$APP_RW_PASSWORD" -v bk_pw="$BACKUP_RO_PASSWORD" <<'SQL'
CREATE ROLE app_rw LOGIN PASSWORD :'app_pw';
CREATE ROLE backup_ro LOGIN PASSWORD :'bk_pw';
SQL
