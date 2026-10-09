#!/usr/bin/env bash
# ==============================================================================
# AEVRIX Automated Production Backup Script (Bash Wrapper)
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

BACKUP_DIR="${1:-${WORKSPACE_ROOT}/backups}"
RETENTION="${2:-7}"

echo "Starting AEVRIX backup to ${BACKUP_DIR} (retention: ${RETENTION} bundles)..."
python3 "${SCRIPT_DIR}/backup.py" --output-dir "${BACKUP_DIR}" --retention "${RETENTION}"
echo "Backup execution finished."
