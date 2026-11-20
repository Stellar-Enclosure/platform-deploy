#!/usr/bin/env bash
set -euo pipefail
repo_root="$(cd -- "$(dirname -- "$0")/.." && pwd -P)"
cd "$repo_root"
umask 077

if [[ "$#" -lt 3 || "$#" -gt 4 || "$1" != "--environment" || "$2" != "staging" || "$3" != "--offline" ||
      ( "$#" == 4 && "$4" != "--release-set" ) ]]; then
  echo "Usage: acceptance/render.sh --environment staging --offline [--release-set]" >&2
  exit 2
fi

schema_python="${STELLAR_SCHEMA_PYTHON:-/usr/bin/python3}"
if [[ "$#" == 4 ]]; then
  exec "$schema_python" -m scripts.checks.workload_release_set
fi

helm_command="${STELLAR_HELM:-helm}"
artifact_dir="${STELLAR_ARTIFACT_DIR:-.private/artifacts}"
bash acceptance/preflight.sh --offline --artifact-dir "$artifact_dir"
if ! "$helm_command" version --short | grep -Eq '^v3\.19\.0(\+|$)'; then
  echo 'BLOCKED: Helm 3.19.0 is required for the locked render' >&2
  exit 1
fi

output=.private/rendered/cilium
mkdir -p "$output"
candidate="$(mktemp "$output/.candidate.XXXXXXXX")"
trap 'rm -f -- "$candidate"' EXIT
"$helm_command" template cilium "$artifact_dir/cilium-1.20.5.tgz" \
  --namespace kube-system --kube-version 1.35.0 \
  --api-versions gateway.networking.k8s.io/v1/GatewayClass \
  --values environments/staging/cilium-platform-values.yaml \
  --values base/network/cilium-cloud-native-values.yaml > "$candidate"

# A private render may contain Helm-generated test certificates. Publish only checked metadata.
mv -- "$candidate" "$candidate.yaml"
candidate="$candidate.yaml"
"$schema_python" scripts/checks/validate_manifests.py "$candidate" --cilium-lock versions.lock.json
mv -- "$candidate" "$output/bundle.yaml"
echo "Stored validated private render in $output/bundle.yaml"
