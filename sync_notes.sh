#!/usr/bin/env bash
#
# Legacy helper: periodic rclone sync in a loop (no YAML config).
# Prefer the syncR2 CLI and a config file; see README.md.
#
# Usage (example):
#   export LOCAL_DIR="/path/to/your/vault"
#   export REMOTE_DIR="cf-r2:your-bucket/sync"
#   export REMOTE_TRASH="cf-r2:your-bucket/trash"
#   export LOG_FILE="${TMPDIR:-/tmp}/rclone_notes_sync.log"
#   ./sync_notes.sh
#
set -euo pipefail

: "${LOCAL_DIR:?Set LOCAL_DIR to the local directory to sync}"
: "${REMOTE_DIR:?Set REMOTE_DIR to the rclone remote:path destination}"
: "${REMOTE_TRASH:?Set REMOTE_TRASH to the rclone remote:path for backup-dir / trash}"
: "${LOG_FILE:?Set LOG_FILE to a writable log file path}"

mkdir -p "$(dirname "$LOG_FILE")"

echo "Starting legacy rclone loop. Log: $LOG_FILE"
echo "Stop with Ctrl+C"

while true; do
  echo "=========================================" >> "$LOG_FILE"
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] sync start..." >> "$LOG_FILE"
  rclone sync "$LOCAL_DIR" "$REMOTE_DIR" --backup-dir "${REMOTE_TRASH}/$(date +%Y%m%d)" -v >> "$LOG_FILE" 2>&1
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] sync done. Sleeping 30m..." >> "$LOG_FILE"
  echo "[$(date '+%H:%M:%S')] OK, next in 30m..."
  sleep 1800
done
