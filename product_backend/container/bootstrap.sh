#!/bin/sh
set -eu

wait_for() {
    service=$1
    shift
    for attempt in $(seq 1 60); do
        if "$@" >/dev/null 2>&1; then
            return 0
        fi
        sleep 1
    done
    echo "Timed out waiting for $service" >&2
    return 1
}

minio_config=$(mktemp -d)
trap 'rm -rf "$minio_config"' EXIT
wait_for PostgreSQL pg_isready -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"
wait_for Redis redis-cli ping
wait_for MinIO timeout 5 minio-client --config-dir "$minio_config" alias set local \
    "$DJANGO_UPLOAD_S3_ENDPOINT" "$AWS_ACCESS_KEY_ID" "$AWS_SECRET_ACCESS_KEY"
minio-client --config-dir "$minio_config" mb --ignore-existing "local/$DJANGO_UPLOAD_BUCKET"
minio-client --config-dir "$minio_config" anonymous set none "local/$DJANGO_UPLOAD_BUCKET"
gosu appuser python manage.py migrate --noinput
supervisorctl -c /etc/room-planner-supervisord.conf start 'application:*'
