#!/bin/sh
set -eu

supervisorctl -c /etc/room-planner-supervisord.conf status 'application:*' >/dev/null
pg_isready -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" >/dev/null
redis-cli ping | grep -qx PONG
curl -fsS --max-time 2 http://127.0.0.1:9000/minio/health/ready >/dev/null
curl -fsS --max-time 2 http://localhost:3000/api/v1/auth/csrf/ >/dev/null
