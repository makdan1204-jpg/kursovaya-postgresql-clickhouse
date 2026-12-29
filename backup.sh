#!/bin/sh
set -eu
umask 077
while :; do
    target="/backups/bench-$(date -u +%Y%m%dT%H%M%SZ).dump"
    pg_dump -Fc -f "$target.part"
    pg_restore -l "$target.part" >/dev/null
    mv "$target.part" "$target"
    printf 'OK %s\n' "$target"
    sleep "${BACKUP_INTERVAL_SECONDS:-86400}"
done
