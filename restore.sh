#!/bin/sh
set -eu
umask 077

FILE="${1:-}"

if [ -z "$FILE" ]; then
    echo "Usage: sh /restore.sh backup-file.dump"
    echo "Available backups:"
    aws --endpoint-url "$S3_ENDPOINT" s3 ls "s3://$S3_BUCKET/"
    exit 2
fi

ARCHIVE="/tmp/restore.dump"
TARGET_DB="${RESTORE_DATABASE:-bench_restore_test}"

echo "Downloading s3://$S3_BUCKET/$FILE"

aws --endpoint-url "$S3_ENDPOINT" \
    s3 cp "s3://$S3_BUCKET/$FILE" "$ARCHIVE"

pg_restore --list "$ARCHIVE" >/dev/null

echo "Recreating test database: $TARGET_DB"

dropdb --if-exists \
    --host "$PGHOST" \
    --port "${PGPORT:-5432}" \
    --username "$PGUSER" "$TARGET_DB"

createdb \
    --host "$PGHOST" \
    --port "${PGPORT:-5432}" \
    --username "$PGUSER" "$TARGET_DB"

pg_restore --exit-on-error --no-owner --no-privileges \
    --host "$PGHOST" \
    --port "${PGPORT:-5432}" \
    --username "$PGUSER" \
    --dbname "$TARGET_DB" "$ARCHIVE"

echo "SUCCESS: restored into database $TARGET_DB"
