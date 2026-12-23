#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
S3_URI=${1:-}
if [[ "$S3_URI" != s3://* ]]; then
  echo "Usage: bash scripts/restore_portal.sh s3://bucket/key [restore-directory]" >&2
  exit 2
fi
if [[ "$S3_URI" == "s3://BUCKET/KEY" || "$S3_URI" == *"<"* || "$S3_URI" == *">"* ]]; then
  echo "Pass the exact S3 URI printed by scripts/backup_portal.sh, not a placeholder." >&2
  exit 2
fi

TIMESTAMP=$(date -u +%Y%m%dT%H%M%SZ)
RESTORE_DIR=${2:-"/tmp/greengrid-restore-$TIMESTAMP"}
TEMP_DIR=$(mktemp -d)
ARCHIVE="$TEMP_DIR/portal.tar.gz"
REGION=$(terraform -chdir="$ROOT_DIR/terraform" output -raw aws_region)

trap 'rm -rf "$TEMP_DIR"' EXIT

if [[ -e "$RESTORE_DIR" ]] && [[ -n "$(find "$RESTORE_DIR" -mindepth 1 -print -quit 2>/dev/null)" ]]; then
  echo "Restore directory must be empty: $RESTORE_DIR" >&2
  exit 1
fi
mkdir -p "$RESTORE_DIR"

aws s3 cp "$S3_URI" "$ARCHIVE" --region "$REGION" --only-show-errors
tar -tzf "$ARCHIVE" | awk '
  /^\// || /(^|\/)\.\.(\/|$)/ { invalid = 1 }
  END { exit invalid }
'
tar -xzf "$ARCHIVE" -C "$RESTORE_DIR"

if [[ ! -d "$RESTORE_DIR/app" || ! -f "$RESTORE_DIR/Dockerfile" || ! -f "$RESTORE_DIR/requirements.txt" ]]; then
  echo "Backup is missing required portal files: $RESTORE_DIR" >&2
  exit 1
fi

printf '%s\n' "$RESTORE_DIR"