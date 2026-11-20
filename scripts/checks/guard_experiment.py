"""Preflight, build, or review one bounded staging guard experiment without cluster access."""

import argparse
from hashlib import file_digest
import ipaddress
import json
import os
from pathlib import Path
import platform
import re
import subprocess
from tempfile import TemporaryDirectory
import time

from jsonschema import Draft7Validator, FormatChecker

from scripts.checks.workload_release_set import ReleaseSetError, _read_object
from scripts.evidence.original_destination import (
    CANDIDATE_DIR, CASES, MAX_UINT64, GuardEvidenceError, qualification_inputs, verify_qualification,
)
from scripts.lib.environment_guard import GuardError, load_registration


BOOT_ID_PATH = Path("/proc/sys/kernel/random/boot_id")
BTF_PATH = Path("/sys/kernel/btf/vmlinux")


def registered_target(root, context):
    stage = root / "environments/staging"
    path = stage / "cluster.json"
    identity = load_registration(path)
    if identity is None or identity.context != context:
        raise GuardEvidenceError("the requested staging context is not registered")
    data, digest = _read_object(path)
    if (data.get("context") != identity.context or data.get("kubeSystemUid") != identity.kube_system_uid
            or data.get("nodes") != dict(identity.nodes)):
        raise GuardEvidenceError("staging node inventory changed during preflight")
    return stage, identity, data, digest


def validate_binding(root, binding, cluster, boot_ids, node, current_boot_id, boot_ns):
    schema, _ = _read_object(root / CANDIDATE_DIR / "bindings.schema.json")
    if not Draft7Validator(schema, format_checker=FormatChecker()).is_valid(binding):
        raise GuardEvidenceError("invalid guard binding schema")
    nodes = dict(cluster.nodes)
    if (not isinstance(boot_ids, dict) or node not in nodes or binding["clusterUid"] != cluster.kube_system_uid
            or binding["nodeUid"] != nodes[node] or binding["bootId"] != boot_ids.get(node)
            or binding["bootId"] != current_boot_id):
        raise GuardEvidenceError("guard binding differs from the registered node or currently observed boot")
    numbers = ("cgroupId", "incarnation", "policyEpoch", "validFromBootNs", "validUntilBootNs")
    if any(int(binding[key]) > MAX_UINT64 for key in numbers):
        raise GuardEvidenceError("guard binding exceeds the kernel integer range")
    start, end = map(int, (binding["validFromBootNs"], binding["validUntilBootNs"]))
    if not start <= boot_ns < end:
        raise GuardEvidenceError("guard binding is outside its current boot-clock lease")
    targets = set()
    for item in binding["targets"]:
        address = ipaddress.ip_address(item["address"])
        if (str(address) != item["address"] or address.is_unspecified
                or (address.version == 6 and address.ipv4_mapped is not None)):
            raise GuardEvidenceError("guard target address is not a supported canonical address")
        target = (address, item["protocol"], item["port"])
        if target in targets:
            raise GuardEvidenceError("guard binding contains duplicate target tuples")
        targets.add(target)


def _run_make(root, target, *parameters):
    try:
        subprocess.run(["make", "--no-print-directory", target, *parameters], cwd=root / CANDIDATE_DIR,
                       capture_output=True, check=True, timeout=90)
    except (OSError, subprocess.SubprocessError) as exc:
        raise GuardEvidenceError(f"guard candidate {target} did not pass on the local Linux node") from exc


def _private_build_dir(root, path):
    scope = root / ".private/guard-candidate"
    target = root / path
    if (target.parent != scope or not re.fullmatch(r"[A-Za-z0-9._ /-]+", str(target))
            or target.resolve() != target or not scope.is_dir() or target.exists()):
        raise GuardEvidenceError("build requires a new directory directly under .private/guard-candidate")
    return target


def _sha256_file(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _build_candidate(root, destination, confirm_scope):
    with TemporaryDirectory(dir=destination.parent, prefix=".guard-build-") as scratch:
        build = Path(scratch) / "output"
        _run_make(root, "build", f"BUILD_DIR={build}")
        digest = _sha256_file(build / "candidate.bpf.o")
        confirm_scope()
        destination.mkdir(mode=0o700)
        published = []
        try:
            for name in ("vmlinux.h", "candidate.bpf.o"):
                target = destination / name
                os.link(build / name, target)
                published.append(target)
        except OSError:
            for path in published:
                path.unlink()
            destination.rmdir()
            raise
    return digest


def _check_node(root, args, identity, data, build_destination=None):
    if args.node not in dict(identity.nodes):
        raise GuardEvidenceError("node is not registered for the approved staging context")
    if platform.system() != "Linux" or not hasattr(time, "CLOCK_BOOTTIME"):
        raise GuardEvidenceError("guard candidate node requires Linux and CLOCK_BOOTTIME")
    binding, binding_sha = _read_object(args.binding)
    boot_id = BOOT_ID_PATH.read_text(encoding="ascii").strip()
    validate_binding(root, binding, identity, data.get("guardBootIds"), args.node, boot_id,
                     time.clock_gettime_ns(time.CLOCK_BOOTTIME))
    btf_digest = _sha256_file(BTF_PATH)

    def confirm_scope():
        if time.clock_gettime_ns(time.CLOCK_BOOTTIME) >= int(binding["validUntilBootNs"]):
            raise GuardEvidenceError("guard binding expired during candidate preparation")
        if boot_id != BOOT_ID_PATH.read_text(encoding="ascii").strip() or _sha256_file(BTF_PATH) != btf_digest:
            raise GuardEvidenceError("local boot or BTF changed during candidate preparation")

    observed = {"schemaVersion": 1, "environment": "staging", "context": identity.context,
                "clusterUid": identity.kube_system_uid, "nodeUid": binding["nodeUid"], "bootId": boot_id,
                "bindingSha256": binding_sha, "kernel": platform.release(), "btfSha256": btf_digest,
                "result": "capabilities-checked"}
    if build_destination is None:
        _run_make(root, "preflight")
        confirm_scope()
    else:
        observed["candidateObjectSha256"] = _build_candidate(root, build_destination, confirm_scope)
        observed["result"] = "candidate-built"
    return observed


def _staging_release(stage, inventory_digest):
    lock, _ = _read_object(stage / "release-set.lock.json")
    if (lock.get("environment") != "staging" or lock.get("status") != "registered"
            or not isinstance(lock.get("inputs"), dict) or lock["inputs"].get("cluster.json") != inventory_digest):
        raise GuardEvidenceError("current staging inventory is not bound to a registered release")
    return lock


def _review(root, identity, data, lock, path):
    receipt, receipt_digest = _read_object(path)
    verify_qualification(receipt, root, lock, identity, data)
    return {"schemaVersion": 1, "environment": "staging", "context": identity.context,
            "clusterUid": identity.kube_system_uid, "result": "reviewed-receipt-matches",
            "releaseInputsSha256": receipt["releaseInputsSha256"], "receiptSha256": receipt_digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    subcommands = parser.add_subparsers(dest="action", required=True)
    for command in ("preflight", "probe"):
        action = subcommands.add_parser(command, allow_abbrev=False)
        action.add_argument("--environment", required=True, choices=("staging",))
        action.add_argument("--context", required=True)
        action.add_argument("--synthetic-only", action="store_true", required=True)
        action.add_argument("--node", required=command == "preflight")
        action.add_argument("--binding", type=Path, required=command == "preflight")
        if command == "probe":
            operation = action.add_mutually_exclusive_group(required=True)
            operation.add_argument("--build-dir", type=Path)
            operation.add_argument("--evidence", type=Path)
            operation.add_argument("--input-scope", action="store_true")
    args = parser.parse_args()
    if args.action == "probe":
        if args.build_dir is not None and (not args.node or args.binding is None):
            parser.error("local candidate build requires --node and --binding")
        if args.build_dir is None and (args.node or args.binding is not None):
            parser.error("release scope and evidence review use the complete registered node set")

    root = Path.cwd().resolve()
    try:
        stage, identity, data, inventory_digest = registered_target(root, args.context)
        if args.action == "preflight":
            result = _check_node(root, args, identity, data)
        elif args.build_dir is not None:
            result = _check_node(root, args, identity, data, _private_build_dir(root, args.build_dir))
        else:
            lock = _staging_release(stage, inventory_digest)
            if args.input_scope:
                fingerprint, cilium = qualification_inputs(root, lock)
                result = {"schemaVersion": 1, "result": "input-scope", "environment": "staging",
                          "context": identity.context, "clusterUid": identity.kube_system_uid,
                          "releaseInputsSha256": fingerprint, "ciliumVersion": cilium, "cases": sorted(CASES)}
            else:
                result = _review(root, identity, data, lock, args.evidence)
    except (GuardEvidenceError, GuardError, ReleaseSetError) as exc:
        parser.exit(1, f"BLOCKED: {exc}\n")
    except (OSError, ValueError, TypeError, RuntimeError):
        parser.exit(1, "BLOCKED: guard candidate input or local observation could not be verified\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
