#!/bin/sh

set -e

if [ -n "$POSTGRES_PASSWORD_FILE" ]; then
    export POSTGRES_PASSWORD=$(tr -d '\n' < "$POSTGRES_PASSWORD_FILE")
fi

if [ -n "$REDIS_PASSWORD_FILE" ]; then
    export REDIS_PASSWORD=$(tr -d '\n' < "$REDIS_PASSWORD_FILE")
fi

exec "$@"
