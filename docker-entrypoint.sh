#!/bin/sh
set -e

mkdir -p /data
chown -R appuser:appuser /data

runuser -u appuser -- alembic upgrade head

exec runuser -u appuser -- "$@"
