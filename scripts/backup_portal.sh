#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
BUCKET=$(terraform -chdir="$ROOT_DIR/terraform" output -raw artifact_bucket)
REGION=$(terraform -chdir="$ROOT_DIR/terraform" output -raw aws_region)
COMMIT=$(git -C "$ROOT_DIR" rev-parse --short HEAD)
TIMESTAMP=$(date -u +%Y%m%dT%H%M%SZ)
OBJECT_KEY="backups/$COMMIT/$TIMESTAMP/portal.tar.gz"
TEMP_DIR=$(mktemp -d)
ARCHIVE="$TEMP_DIR/portal.tar.gz"

trap 'rm -rf "$TEMP_DIR"' EXIT

printf 'commit=%s\ncreated_utc=%s\n' \
  "$(git -C "$ROOT_DIR" rev-parse HEAD)" "$TIMESTAMP" \
  > "$TEMP_DIR/manifest.txt"

tar -czf "$ARCHIVE" \
  -C "$ROOT_DIR" \
  app Dockerfile requirements.txt \
  ansible/site.yml ansible/incident-failure.yml ansible/requirements.yml \
  ansible/roles/portal \
  -C "$TEMP_DIR" manifest.txt

CHECKSUM=$(sha256sum "$ARCHIVE" | awk '{print $1}')
aws s3 cp "$ARCHIVE" "s3://$BUCKET/$OBJECT_KEY" \
  --region "$REGION" \
  --sse AES256 \
  --only-show-errors

aws s3api head-object \
  --bucket "$BUCKET" \
  --key "$OBJECT_KEY" \
  --region "$REGION" \
  --query '{VersionId:VersionId,ContentLength:ContentLength,LastModified:LastModified}' \
  --output table

printf 'Backup: s3://%s/%s\nSHA256: %s\n' "$BUCKET" "$OBJECT_KEY" "$CHECKSUM"