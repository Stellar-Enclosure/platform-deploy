#!/usr/bin/env bash
set -euo pipefail
repo_root="$(cd -- "$(dirname -- "$0")/.." && pwd -P)"
cd "$repo_root"
umask 077

if [[ "$#" -lt 4 || "$1" != "--environment" || "$2" != "staging" ||
      "$3" != "--synthetic-only" || "$4" != "--no-production-dns" ]]; then
  echo 'Usage: acceptance/cutover-rehearsal.sh --environment staging --synthetic-only --no-production-dns <rehearsal gate options>' >&2
  exit 2
fi
shift 4

for arg in "$@"; do
  case "$arg" in
    --suite|--suite=*)
      echo 'BLOCKED: cutover rehearsal requires the full gate' >&2
      exit 2
      ;;
  esac
done

schema_python="${STELLAR_SCHEMA_PYTHON:-python3}"
exec "$schema_python" -m scripts.checks.check_cutover_gate "$@"
