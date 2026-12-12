#!/bin/sh
set -eu

chown -R appuser:appuser /data/redis
exec /usr/bin/supervisord -n -c /etc/room-planner-supervisord.conf
