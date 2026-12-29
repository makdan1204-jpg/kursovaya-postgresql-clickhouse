#!/bin/sh
set -eu

: "${S3_ENDPOINT:?S3_ENDPOINT is required}"
: "${S3_BUCKET:?S3_BUCKET is required}"

echo "Waiting for MinIO..."

until aws --endpoint-url "$S3_ENDPOINT" s3api list-buckets >/dev/null 2>&1; do
    sleep 2
done

if ! aws --endpoint-url "$S3_ENDPOINT" s3api head-bucket \
    --bucket "$S3_BUCKET" >/dev/null 2>&1; then
    aws --endpoint-url "$S3_ENDPOINT" s3 mb "s3://$S3_BUCKET"
fi

echo "S3 bucket is ready: $S3_BUCKET"
