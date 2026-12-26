#!/usr/bin/env bash
set -euo pipefail

ENC_FILE="${1:?Usage: restore_pg.sh <path-to-backup.dump.enc>}"
: "${POSTGRES_HOST:?Set POSTGRES_HOST}"
: "${POSTGRES_PORT:?Set POSTGRES_PORT}"
: "${POSTGRES_DB:?Set POSTGRES_DB}"
: "${POSTGRES_USER:?Set POSTGRES_USER}"
: "${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD}"
: "${BACKUP_PASSPHRASE:?Set BACKUP_PASSPHRASE}"

if [ -f "${ENC_FILE}.sha256" ]; then
  (cd "$(dirname "$ENC_FILE")" && sha256sum -c "$(basename "${ENC_FILE}.sha256")")
fi

TMP_DUMP="$(mktemp /tmp/mng_erp_restore_XXXXXX.dump)"
trap 'rm -f "$TMP_DUMP"' EXIT

openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
  -in "$ENC_FILE" \
  -out "$TMP_DUMP" \
  -pass "pass:${BACKUP_PASSPHRASE}"

PGPASSWORD="$POSTGRES_PASSWORD" pg_restore \
  -h "$POSTGRES_HOST" \
  -p "$POSTGRES_PORT" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  --clean \
  --if-exists \
  "$TMP_DUMP"

echo "Restore selesai ke database: $POSTGRES_DB"
