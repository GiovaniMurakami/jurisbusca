#!/bin/sh
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
export PYTHONPATH="$root/src${PYTHONPATH:+:$PYTHONPATH}"
if [ -f "$root/.env.mcp" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$root/.env.mcp"
  set +a
fi
if [ -x "$root/.venv/bin/python" ]; then
  exec "$root/.venv/bin/python" -m tjsp_cjsg.mcp_server
fi
exec python3 -m tjsp_cjsg.mcp_server
