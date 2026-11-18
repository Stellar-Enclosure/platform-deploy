#!/usr/bin/env bash
set -euo pipefail
repo_root="$(cd -- "$(dirname -- "$0")/.." && pwd -P)"
cd "$repo_root"
export PYTHONDONTWRITEBYTECODE=1

python3 - "$@" <<'PY'
import argparse
from hashlib import sha256
import json
import re
from pathlib import Path
from scripts.lib.environment_guard import GuardError, load_registration, verify

parser = argparse.ArgumentParser(description="Read-only platform deployment preflight")
mode = parser.add_mutually_exclusive_group(required=True)
mode.add_argument("--offline", action="store_true")
mode.add_argument("--context")
parser.add_argument("--environment", choices=("staging",), default="staging")
parser.add_argument("--read-only", action="store_true", help="only read operations are supported")
parser.add_argument("--artifact-dir", type=Path)
args = parser.parse_args()

try:
    if args.offline:
        load_registration()
        provenance = {"step": 1, "mode": "offline", "source": "platform-preflight", "testIds": ["TEST-010"]}
    else:
        scope = verify(args.context)
        provenance = {"step": 1, "mode": "staging", "source": "platform-preflight",
                      "context": scope.context, "clusterUid": scope.kube_system_uid, "testIds": ["TEST-014"]}
    lock = json.loads(Path("versions.lock.json").read_text(encoding="utf-8"))
    if lock.get("schemaVersion") != 1:
        raise ValueError("invalid version lock")
    observations = []
    for name, item in lock["artifacts"].items():
        digest = item["sha256"]
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or not re.fullmatch(r"https://[^\s]+", item["source"]):
            raise ValueError("invalid upstream artifact lock")
        status = "locked"
        if args.artifact_dir:
            filename = item["filename"]
            if Path(filename).name != filename or filename in (".", ".."):
                raise ValueError("invalid upstream artifact filename")
            with (args.artifact_dir / filename).open("rb") as artifact:
                checksum = sha256()
                for chunk in iter(lambda: artifact.read(1024 * 1024), b""):
                    checksum.update(chunk)
            if checksum.hexdigest() != digest:
                raise ValueError(f"upstream {name} digest mismatch")
            status = "verified"
        observations.append({"kind": "Artifact", "name": name, "sha256": digest, "status": status})
    for name, image in lock["images"].items():
        if not re.fullmatch(r"[^@\s]+@sha256:[0-9a-f]{64}", image):
            raise ValueError("a container image is not pinned by digest")
        observations.append({"kind": "Image", "name": name, "image": image, "status": "locked"})
    output = Path(".private/evidence/preflight")
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    destination = output / ("offline.json" if args.offline else "staging.json")
    destination.write_text(json.dumps({"schemaVersion": 1, "provenance": provenance,
                                      "observations": observations}, indent=2, sort_keys=True) + "\n")
except (GuardError, OSError, ValueError, KeyError, TypeError) as exc:
    parser.exit(1, f"BLOCKED: {exc}\n")
print("Read-only preflight passed")
PY
