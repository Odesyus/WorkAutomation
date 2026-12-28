#!/usr/bin/env bash
cd "$(dirname "$0")"

export SERVER_MODE="1"
export HOST="${HOST:-0.0.0.0}"
export PORT="${PORT:-8081}"
export PHONE_BRIDGE_PORT="${PHONE_BRIDGE_PORT:-8080}"

echo "[*] Otomasyon Dashboard baslatiliyor (http://0.0.0.0:${PORT})..."
exec ./venv/bin/python app.py
