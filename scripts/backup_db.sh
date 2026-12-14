#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${1:-./backups}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
mkdir -p "${BACKUP_DIR}"

POSTGRES_USER="${POSTGRES_USER:-sms_user}"
POSTGRES_DB="${POSTGRES_DB:-student_management}"
OUT_FILE="${BACKUP_DIR}/sms_${TIMESTAMP}.sql.gz"

echo "[backup] Dumping PostgreSQL database '${POSTGRES_DB}' to ${OUT_FILE}..."
docker exec sms-postgres pg_dump -U "${POSTGRES_USER}" "${POSTGRES_DB}" | gzip > "${OUT_FILE}"
echo "[backup] Backup complete: ${OUT_FILE}"
