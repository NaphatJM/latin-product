#!/bin/sh
set -eu

chown -R appuser:appuser /data/redis /data/minio
exec /usr/bin/supervisord -n -c /etc/room-planner-supervisord.conf
