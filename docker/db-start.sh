#!/bin/sh
# Entrypoint контейнера PostgreSQL: задаёт или генерирует локальный пароль БД в общий том `/run/catalog`
# и передаёт его через POSTGRES_PASSWORD_FILE до запуска штатного `docker-entrypoint.sh`.
set -eu
# Создаём пароль один раз в томе, доступном только db и api.
if [ -n "${POSTGRES_PASSWORD:-}" ]; then
  printf %s "$POSTGRES_PASSWORD" > /run/catalog/db-password
elif [ "$ENV" = development ] && [ "${GENERATE_LOCAL_SECRETS:-}" = 1 ]; then
  if [ ! -s /run/catalog/db-password ]; then
    head -c 48 /dev/urandom | base64 > /run/catalog/db-password
  fi
else
  echo "Set POSTGRES_PASSWORD" >&2
  exit 1
fi
chmod 0444 /run/catalog/db-password
unset POSTGRES_PASSWORD
export POSTGRES_PASSWORD_FILE=/run/catalog/db-password
exec docker-entrypoint.sh postgres
