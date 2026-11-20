#!/usr/bin/env bash
set -euo pipefail
repo_root="$(cd -- "$(dirname -- "$0")/.." && pwd -P)"
cd "$repo_root"
umask 077

schema_python="${STELLAR_SCHEMA_PYTHON:-python3}"
exec "$schema_python" -m scripts.checks.check_cutover_gate "$@" --suite conditions
