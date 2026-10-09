#!/usr/bin/env bash
# ==============================================================================
# AEVRIX Production Restore Script (Bash Wrapper)
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ "$#" -lt 1 ]; then
    echo "Usage: $0 <path-to-aevrix_backup_timestamp.tar.gz>"
    exit 1
fi

BUNDLE_FILE="$1"

echo "Starting AEVRIX restoration from ${BUNDLE_FILE}..."
python3 "${SCRIPT_DIR}/restore.py" "${BUNDLE_FILE}"
echo "Restoration finished."
