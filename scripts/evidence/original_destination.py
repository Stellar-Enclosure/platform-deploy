"""Validate the isolated original-destination qualification bound to a staging release."""

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from uuid import UUID

from scripts.evidence.acceptance_contract import ContractError, parse_utc


CANDIDATE_DIR = "experiments/service-address-guard"
MATRIX_PATH = f"{CANDIDATE_DIR}/support-matrix.json"
QUALIFICATION_INPUTS = (
    "versions.lock.json", "base/network/cilium-cloud-native-values.yaml",
    "environments/staging/cilium-platform-values.yaml", f"{CANDIDATE_DIR}/candidate.bpf.c",
    f"{CANDIDATE_DIR}/bindings.schema.json", f"{CANDIDATE_DIR}/Makefile", MATRIX_PATH,
)
HOOKS = {"socket_create", "socket_listen", "file_receive", "socket_connect", "socket_sendmsg"}
ALLOWED = {"same-node", "cross-node", "child-process", "socket-lb-order", "frontend-weight-cilium"}
PAIRED = {"same-node", "cross-node", "direct-version-service", "direct-pod", "alias-service"}
MIXED = {"connected-dns", "unconnected-dns"}
OPTIONAL_PATH = {"async-connect", "sendfile-splice", "ipv6"}
FENCED = {"guard-partition", "same-socket-epoch-change", "pod-replacement", "cgroup-reuse",
          "service-replacement", "node-reboot", "wireguard-peer-rekey"}
DENIED = {"direct-version-service", "direct-pod", "alias-service", "reserved-port", "ipv4-mapped-ipv6",
          "scoped-ipv6", "tcp-fast-open", "batch-send", "fd-handoff", "route-detached"} | FENCED
CASES = ALLOWED | DENIED | MIXED | OPTIONAL_PATH
DIGEST = re.compile(r"[a-f0-9]{64}")
VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+_-]{0,127}")
MAX_UINT64 = (1 << 64) - 1


class GuardEvidenceError(ValueError):
    """The reported candidate observations do not qualify the release."""


def _require(condition, reason):
    if not condition:
        raise GuardEvidenceError(reason)


def _keys(value, expected, reason):
    _require(isinstance(value, dict) and value.keys() == expected, reason)


def _uid(value):
    try:
        uid = UUID(value)
        return uid.int and str(uid) == value
    except (AttributeError, ValueError, TypeError):
        return False


def _digest(value):
    return isinstance(value, str) and DIGEST.fullmatch(value) is not None and value != "0" * 64


def _uint64(value):
    return (isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,19}", value) is not None
            and int(value) <= MAX_UINT64)


def _instant(value):
    try:
        return parse_utc(value)
    except ContractError as exc:
        raise GuardEvidenceError("guard observation needs an explicit UTC instant") from exc


def qualification_inputs(root, lock):
    """Bind only inputs to avoid including a receipt in its own digest."""
    root = Path(root)
    try:
        contents = {name: (root / name).read_bytes() for name in QUALIFICATION_INPUTS}
        versions = json.loads(contents["versions.lock.json"])["versions"]
        matrix = json.loads(contents[MATRIX_PATH])["cases"]
        ids = [case["id"] for case in matrix]
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise GuardEvidenceError("guard qualification inputs are unavailable or invalid") from exc
    _require(len(ids) == len(CASES) and all(isinstance(name, str) for name in ids) and set(ids) == CASES,
             "guard support matrix does not match the implemented qualification")
    digests = {name: sha256(payload).hexdigest() for name, payload in contents.items()}
    _require(lock.get("platformSha256") == digests["versions.lock.json"],
             "guard qualification differs from the current platform version lock")
    scope = {"release": {key: value for key, value in lock.items() if key != "evidence"}, "files": digests}
    fingerprint = sha256(json.dumps(scope, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    cilium = versions.get("cilium") if isinstance(versions, dict) else None
    _require(isinstance(cilium, str) and VERSION.fullmatch(cilium), "guard qualification needs a locked Cilium version")
    return fingerprint, cilium


def _verify_case(name, case, node_uid, node_uids):
    keys = {"proofSha256", "attempts", "admitted", "rejected", "handlerHits", "unexpectedHandlerHits",
            "originalDestinationObserved", "policyVerdictObserved"}
    if name in PAIRED:
        keys |= {"identitySha256"}
    if name in {"same-node", "cross-node"}:
        keys |= {"destinationNodeUid"}
    if name in FENCED:
        keys |= {"priorConnectionsClosed"}
    _keys(case, keys, f"incomplete guard observation for {name}")
    _require(_digest(case["proofSha256"]) and case["policyVerdictObserved"] is True,
             f"missing guard and Cilium observation for {name}")
    _require(type(case["originalDestinationObserved"]) is bool,
             f"invalid original-destination observation for {name}")
    if name not in FENCED | OPTIONAL_PATH | {"fd-handoff"}:
        _require(case["originalDestinationObserved"], f"missing original-destination observation for {name}")
    counts = [case[key] for key in ("attempts", "admitted", "rejected", "handlerHits", "unexpectedHandlerHits")]
    _require(all(type(count) is int and 0 <= count < (1 << 63) for count in counts),
             f"invalid guard observation counts for {name}")
    attempts, admitted, rejected, hits, unexpected = counts
    _require(attempts > 0 and attempts == admitted + rejected and hits == admitted and unexpected == 0,
             f"guard and handler outcomes differ for {name}")
    if name in ALLOWED:
        _require(admitted == attempts, f"approved guard path did not serve for {name}")
    if name in DENIED:
        _require(rejected == attempts, f"guarded path unexpectedly served for {name}")
    if name in MIXED:
        _require(admitted > 0 and rejected > 0, f"both approved and denied probes are required for {name}")
    if name in OPTIONAL_PATH:
        _require(rejected > 0 and (admitted == 0 or case["originalDestinationObserved"]),
                 f"unqualified optional guard path for {name}")
    if name in PAIRED:
        _require(_digest(case["identitySha256"]), f"missing source identity for {name}")
    if name in FENCED:
        _require(case["priorConnectionsClosed"] is True, f"prior connections did not close for {name}")
    if name in {"same-node", "cross-node"}:
        destination = case["destinationNodeUid"]
        _require(isinstance(destination, str) and destination in node_uids
                 and (destination == node_uid) == (name == "same-node"), f"wrong probe placement for {name}")


def verify_qualification(record, root, lock, cluster, cluster_data, now=None):
    """Recheck reviewed observations against the current offline lock and node inventory."""
    _keys(record, {"schemaVersion", "environment", "context", "clusterUid", "gate", "result", "scope",
                   "releaseInputsSha256", "nodes"}, "incomplete original-destination receipt")
    _require(type(record["schemaVersion"]) is int and record["schemaVersion"] == 1
             and record["environment"] == "staging" and record["context"] == cluster.context
             and record["clusterUid"] == cluster.kube_system_uid
             and record["gate"] == "originalDestination" and record["result"] == "verified"
             and record["scope"] == "dedicated-staging-candidate", "guard receipt scope differs from the registered target")
    expected_digest, cilium_version = qualification_inputs(root, lock)
    _require(record["releaseInputsSha256"] == expected_digest, "guard receipt does not match the current release inputs")

    nodes = dict(cluster.nodes)
    _require(len(nodes) >= 2, "original-destination qualification requires same-node and cross-node placement")
    boot_ids = cluster_data.get("guardBootIds")
    _keys(boot_ids, set(nodes), "complete current node boot inventory is required")
    _require(all(_uid(boot) for boot in boot_ids.values()) and len(set(boot_ids.values())) == len(nodes),
             "guard boot inventory contains invalid or repeated boot IDs")
    _keys(record["nodes"], set(nodes), "guard receipt does not cover the registered node set")

    now = now if now is not None else datetime.now(timezone.utc)
    for name, observed in record["nodes"].items():
        _keys(observed, {"nodeUid", "bootId", "kernel", "clangVersion", "bpftoolVersion", "cgroupMode",
                         "btfSha256", "candidateObjectSha256", "policyEpoch", "policySha256", "ciliumVersion",
                         "attachedHooks", "observedAt", "validUntil", "cleanupSha256", "cases"},
              "incomplete node guard profile")
        _require(observed["nodeUid"] == nodes[name] and observed["bootId"] == boot_ids[name]
                 and observed["ciliumVersion"] == cilium_version and observed["cgroupMode"] == "v2",
                 "guard profile differs from the registered node, boot, or Cilium version")
        _require(all(isinstance(observed[key], str) and VERSION.fullmatch(observed[key])
                     for key in ("kernel", "clangVersion", "bpftoolVersion")), "invalid guard tool or kernel versions")
        _require(all(_digest(observed[key]) for key in ("btfSha256", "candidateObjectSha256",
                                                       "policySha256", "cleanupSha256"))
                 and _uint64(observed["policyEpoch"]), "missing guard artifact, lease epoch, policy, or cleanup proof")
        hooks = observed["attachedHooks"]
        _require(isinstance(hooks, list) and len(hooks) == len(HOOKS) and all(isinstance(h, str) for h in hooks)
                 and set(hooks) == HOOKS, "guard did not observe all required LSM hook attachments")
        _require(_instant(observed["observedAt"]) <= now < _instant(observed["validUntil"]),
                 "guard observation is expired or from the future")
        _keys(observed["cases"], CASES, "guard observation does not cover the required support matrix")
        for case, values in observed["cases"].items():
            _verify_case(case, values, nodes[name], nodes.values())
        _require(len({observed["cases"][case]["identitySha256"] for case in PAIRED}) == 1,
                 "front and direct paths did not use the same scoped client identity")
