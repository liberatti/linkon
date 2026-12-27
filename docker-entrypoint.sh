#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
    mkdir -p /app/run /app/data /data /etc/wireguard /etc/nftables.d
    touch /etc/nftables.conf

    chown -R root:wguser /app/run
    chmod 0755 /app/run

    chown -R wguser:wguser /app/data /data /etc/wireguard /etc/nftables.d /etc/nftables.conf

    # Start the root-owned control socket daemon so wguser never needs sudo.
    PYTHONPATH=/app python3 /app/api/gunicorn_controller.py &
    CTL_PID=$!
    trap 'kill -TERM "$CTL_PID" 2>/dev/null || true' EXIT

    for _ in $(seq 1 50); do
        if [ -S /app/run/gunicorn-ctl.sock ]; then
            break
        fi
        sleep 0.1
    done

    exec runuser -u wguser -- "$@"
fi

mkdir -p "${DATA_PATH:-/app/data}" 2>/dev/null || true
exec "$@"
