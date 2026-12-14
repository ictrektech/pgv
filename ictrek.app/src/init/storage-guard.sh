#!/bin/sh
# Run before the image entrypoints, which can create data and change ownership.
set -eu
stop() { echo "PGV storage not ready: $*" >&2; exit 1; }
mounted() {
    [ -d "$1" ] && [ ! -L "$1" ] &&
        awk -v path="$1" '$5 == path && $6 ~ /^rw(,|$)/ { found=1 } END { exit !found }' /proc/self/mountinfo ||
        stop "missing or read-only bind $1"
}
case "$1" in
  migrate)
    mounted /pgv-storage
    mounted /pgv-check
    # VOS volume paths are /share/<volume>/apps/... . An unmounted
    # /share directory on the root filesystem must never become a new DB.
    case "${PGV_STORAGE_SOURCE:?missing VOS storage path}" in
      /share/*)
        root=$(awk '$5 == "/pgv-storage" {print $4}' /proc/self/mountinfo)
        [ -n "$root" ] && [ "$root" != "$PGV_STORAGE_SOURCE" ] || stop 'share is not mounted'
        ;;
    esac
    cd /pgv-storage
    fresh=no
    if [ -f /pgv-check/initialized ]; then
        [ -f .pgv-migration.lock ] || stop 'storage replaced or migration history missing'
        [ -f viewer/.pgv-ready ] && [ -f redis/.pgv-ready ] || stop 'data directories replaced'
    fi
    for dir in data config viewer redis; do
        # A PG16 cutover can have temporarily renamed data.
        if [ "$dir" = data ] && [ -f .pgv-cutover-in-progress ] && [ ! -e data ]; then continue; fi
        [ -d "$dir" ] && [ ! -L "$dir" ] || stop "missing storage directory $dir"
    done
    if [ ! -s data/PG_VERSION ] && [ ! -f .pgv-cutover-in-progress ]; then
        # Only VOS-provisioned pristine storage may bootstrap. The migration
        # lock survives restarts, including upgrades from pre-guard releases.
        extras=$(find . -mindepth 1 -maxdepth 1 ! -name data ! -name config ! -name viewer ! -name redis -print -quit)
        [ -z "$extras" ] || stop 'cluster missing on previously used storage'
        contents=$(find data config viewer redis -mindepth 1 -print -quit)
        [ -z "$contents" ] || stop 'existing storage has no PG_VERSION'
        fresh=yes
    fi
    if [ "$fresh" = no ]; then
        [ -s redis/appendonlydir/appendonly.aof.manifest ] || [ -s redis/appendonly.aof ] ||
            stop 'existing Redis persistence missing'
    fi
    /bin/bash /init/auto-migrate.sh
    if [ -s data/PG_VERSION ]; then
        [ "$(cat data/PG_VERSION)" = 17 ] && [ -s data/global/pg_control ] || stop 'incomplete cluster'
    else
        [ "$fresh" = yes ] || stop 'initialization not authorized'
        (set -C; echo new > config/.pgv-init-once)
        (set -C; echo new > redis/.pgv-init-once)
    fi
    for dir in redis viewer; do
        [ ! -L "$dir/.pgv-ready" ] || stop 'invalid readiness file'
        if [ ! -f "$dir/.pgv-ready" ]; then (set -C; echo "$dir" > "$dir/.pgv-ready"); fi
    done
    touch /pgv-check/initialized
    ;;
  postgres)
    shift
    mounted /var/lib/postgresql/data
    mounted /etc/ictrek-pgv
    [ "$PGDATA" = /var/lib/postgresql/data ] || stop 'unexpected PGDATA'
    if [ -s "$PGDATA/PG_VERSION" ]; then
        [ "$(cat "$PGDATA/PG_VERSION")" = 17 ] && [ -s "$PGDATA/global/pg_control" ] || stop 'incomplete cluster'
    else
        empty=$(find "$PGDATA" -mindepth 1 -print -quit)
        [ -z "$empty" ] && [ -f /etc/ictrek-pgv/.pgv-init-once ] || stop 'missing cluster'
        rm /etc/ictrek-pgv/.pgv-init-once
    fi
    exec /usr/local/bin/docker-entrypoint.sh "$@"
    ;;
  redis|viewer)
    mounted /data
    [ "$(cat /data/.pgv-ready)" = "$1" ] || stop "unverified $1 directory"
    if [ "$1" = viewer ]; then exec tini -- /bin/sh /app/vos/entrypoint.sh; fi
    if [ -f /data/.pgv-init-once ]; then
        rm /data/.pgv-init-once
    else
        [ -s /data/appendonlydir/appendonly.aof.manifest ] || [ -s /data/appendonly.aof ] ||
            stop 'missing Redis append-only log'
    fi
    exec /usr/local/bin/docker-entrypoint.sh redis-server --appendonly yes --appendfsync everysec --maxmemory-policy noeviction --requirepass "$REDIS_PASSWORD"
    ;;
  *) stop 'unknown service' ;;
esac
