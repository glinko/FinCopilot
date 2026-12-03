#!/bin/sh
set -eu
umask 077
# Generate private configuration in the owned volume; no password in argv/logs.
printf 'bind 0.0.0.0\nprotected-mode yes\nrequirepass %s\nappendonly yes\nappendfsync everysec\nmaxmemory 64mb\nmaxmemory-policy noeviction\nsave ""\n' "$REDIS_PASSWORD" > /data/fincopilot.conf
chown redis:redis /data/fincopilot.conf
exec /usr/local/bin/docker-entrypoint.sh redis-server /data/fincopilot.conf
