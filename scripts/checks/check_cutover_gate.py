"""Check a signed, isolated native cutover rehearsal using local evidence only."""

import argparse
import csv
from datetime import datetime, timezone
from hashlib import file_digest, sha256
from io import StringIO
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
from tempfile import TemporaryDirectory

from scripts.checks.accept_release_evidence import evaluate, load_context, read_evidence
from scripts.evidence.acceptance_contract import HASH, SNOWFLAKE_EPOCH, TEST_IDS, VERSION, parse_utc
from scripts.evidence.scrub import MAX_JSON_BYTES, _scan, _unique_pairs


MAP_FIELDS = (
    "contract_id", "kind", "legacy_repo", "legacy_commit", "legacy_path", "legacy_sha256",
    "native_repo", "native_path", "native_contract", "exposure", "native_protocol",
    "owner", "authorization", "migration", "rollback", "test_id",
)
CONTRACT_KINDS = {"http", "rpc", "browser", "mcp", "model", "callback", "run", "storage", "job", "config"}
COMPONENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
PUBLIC_PROTOCOLS = {"https-json", "https-sse", "https-pkce", "https-mcp", "https-adapter"}
PROTOCOLS = PUBLIC_PROTOCOLS | {"http", "h2c", "postgresql", "rediss"}
BROWSER_IDS = {
    "PORTAL_SIGN_IN", "STANDALONE_SIGN_IN", "DIRECT_REST", "SSE_RESUME", "ACCESS_REAUTHORIZE",
    "WRONG_AUDIENCE", "WRONG_TENANT", "TENANT_SWITCH", "LOCAL_LOGOUT", "GLOBAL_LOGOUT",
    "BROWSER_CREDENTIAL_BOUNDARY",
}
FALLBACK_ASSETS = {
    "images": "images.oci.tar", "routes": "routes.yaml", "policies": "policies.yaml",
    "config": "config.json", "dataCheckpoint": "checkpoint.json",
}
ROLES = ("network", "dba")
SUITES = {
    "network": ("TEST-003", "TEST-010", "TEST-014"),
    "conditions": ("TEST-001", "TEST-002", "TEST-006", "TEST-010"),
    "traffic": ("TEST-004", "TEST-005", "TEST-013"),
    "wireguard": ("TEST-015",),
    "faults": ("TEST-002", "TEST-005", "TEST-006", "TEST-007", "TEST-014", "TEST-015", "TEST-016"),
}
PROOF_RULES = {
    "isolation": {"syntheticOnly": True, "productionDnsWrites": 0, "productionTraffic": 0},
    "legacy-inventory": {"unmappedUrls": 0, "unmappedJobs": 0, "unmappedStorage": 0,
                         "unresolvedMcpConflicts": 0, "unmappedProtocols": 0},
    "drain": {"inFlightWrites": 0, "unrecoverableRuns": 0, "unsettledQuota": 0,
              "unreconciledCallbacks": 0, "uncheckpointedTasks": 0},
    "legacy-fenced": {"oldWriters": 0, "oldConsumers": 0, "oldPublishers": 0, "oldSchedulers": 0,
                      "oldCredentialsActive": 0, "oldIngressAccepts": 0},
    "restore": {"rowCountMismatches": 0, "digestMismatches": 0, "brokenReferences": 0, "lostTombstones": 0,
                "ambiguousIdempotencyRecords": 0, "lostSettlements": 0, "replayedCompletedJobs": 0,
                "checkpointRestored": True, "fallbackRestored": True},
    "protection": {"gatewayClass": "cilium", "productionGuardQualified": True,
                   "failedFirewallProbes": 0, "plaintextFallbacks": 0},
    "sole-handoff": {"nativeVipOwners": 1, "nativeWriters": 1, "nativeConsumers": 1, "oldIngressAccepts": 0,
                     "externalProbePassed": True, "internalProbePassed": True, "productionTrafficMirrors": 0},
}


class CutoverError(ValueError):
    """One or more required staging rehearsal observations could not be verified."""


def _require(assertion, reason):
    if not assertion:
        raise CutoverError(reason)


def _fields(value, names, label):
    _require(isinstance(value, dict) and value.keys() == set(names), f"invalid {label} fields")


def _match(value, regex):
    return isinstance(value, str) and bool(regex.fullmatch(value))


def _safe_relative(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9._/-]{1,512}", value):
        return False
    relative = PurePosixPath(value)
    return not relative.is_absolute() and relative.as_posix() == value and value != "." and ".." not in relative.parts


def _digest_binding(value, actual, label):
    _require(_match(value, HASH) and value == actual, f"{label} digest differs")


def _read_regular(path, label):
    path = Path(path).absolute()
    _require(path.resolve() == path, f"unsafe {label} path")
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as exc:
        raise CutoverError(f"{label} is unavailable") from exc
    stream = os.fdopen(descriptor, "rb")
    if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
        stream.close()
        raise CutoverError(f"expected a regular {label} file")
    return stream


def _bytes(path, label, limit=MAX_JSON_BYTES):
    with _read_regular(path, label) as stream:
        payload = stream.read(limit + 1)
    _require(0 < len(payload) <= limit, f"empty or oversized {label}")
    return payload


def _json(payload, label):
    try:
        parsed = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique_pairs)
        _scan(parsed)
    except (ValueError, RecursionError) as exc:
        raise CutoverError(f"invalid or sensitive {label} JSON") from exc
    _require(isinstance(parsed, dict), f"expected {label} object")
    return parsed


def _document(path, label, expected):
    payload = _bytes(path, label)
    _digest_binding(expected, sha256(payload).hexdigest(), label)
    return _json(payload, label)


def _verify_signatures(bundle, payload, trust):
    _fields(trust, ROLES, "trusted owner")
    identities = set()
    # Copy the already checked bytes into an isolated directory before invoking OpenSSL.
    with TemporaryDirectory(prefix="stellar-cutover-") as scratch:
        base = Path(scratch)
        message = base / "rehearsal.json"
        message.write_bytes(payload)
        for role in ROLES:
            path, fingerprint = trust[role]
            key = _bytes(path, f"{role} public key", 32_768)
            _digest_binding(fingerprint, sha256(key).hexdigest(), f"{role} trusted public key")
            key_path, signature = base / f"{role}.pem", base / f"{role}.sig"
            key_path.write_bytes(key)
            signature.write_bytes(_bytes(bundle / f"{role}.sig", f"{role} signature", 16_384))
            try:
                normalized = subprocess.run(
                    ["openssl", "pkey", "-pubin", "-in", key_path, "-pubout", "-outform", "DER"],
                    check=True, capture_output=True, timeout=10,
                ).stdout
                fingerprint = sha256(normalized).hexdigest()
                _require(fingerprint not in identities, "network and DBA signers must be distinct")
                identities.add(fingerprint)
                subprocess.run(
                    ["openssl", "dgst", "-sha256", "-verify", key_path, "-signature", signature, message],
                    check=True, capture_output=True, timeout=10,
                )
            except (subprocess.SubprocessError, OSError) as exc:
                raise CutoverError(f"{role} signature could not be verified") from exc


def _contract_map(path, expected):
    data = _bytes(path, "contract map")
    _digest_binding(expected, sha256(data).hexdigest(), "contract map")
    try:
        table = csv.DictReader(StringIO(data.decode("utf-8")), strict=True)
        _require(tuple(table.fieldnames or ()) == MAP_FIELDS, "contract map has unexpected columns")
        ids, kinds = set(), set()
        for row in table:
            _require(row.keys() == set(MAP_FIELDS) and all(
                isinstance(value, str) and value and value == value.strip()
                and len(value) <= 512 and not any(ord(char) < 32 for char in value)
                for value in row.values()
            ), "incomplete contract map entry")
            _scan(list(row.values()))
            contract_id, kind = row["contract_id"], row["kind"]
            _require(_match(contract_id, COMPONENT) and contract_id not in ids
                     and kind in CONTRACT_KINDS and row["test_id"] in TEST_IDS, "invalid contract identity")
            _require(all(_match(row[field], COMPONENT) for field in ("legacy_repo", "native_repo", "owner"))
                     and _match(row["legacy_commit"], VERSION) and _match(row["legacy_sha256"], HASH)
                     and _safe_relative(row["legacy_path"]) and _safe_relative(row["native_path"]),
                     "contract has incomplete source or owner provenance")
            protocol = row["native_protocol"]
            _require(row["exposure"] in ("internal", "north") and protocol in PROTOCOLS,
                     "contract lacks the native transport binding")
            if row["exposure"] == "north":
                _require(protocol in PUBLIC_PROTOCOLS, "northbound contract lacks an approved public protocol")
                if kind == "rpc":
                    _require(protocol in ("https-json", "https-adapter"), "northbound RPC requires a protocol replacement")
            ids.add(contract_id)
            kinds.add(kind)
    except (UnicodeError, csv.Error) as exc:
        raise CutoverError("invalid contract map CSV") from exc
    _require(kinds == CONTRACT_KINDS, "contract map categories are incomplete")
    return ids


def _window(value, start, finish, label):
    instant = parse_utc(value)
    _require(start <= instant <= finish, f"{label} observation time differs")
    return instant


def _all_accepted(path, context, expected):
    reports, digests, rejected = read_evidence(path)
    _require(not rejected and expected == digests and digests.keys() == set(TEST_IDS),
             "acceptance bytes differ, are missing, or failed validation")
    results = evaluate(reports, context)
    _require(all(result["status"] == "PASS" for result in results.values()), "acceptance is incomplete or failed")
    return reports


def _verify_proofs(bundle, context, proofs, contracts, start, finish):
    _fields(proofs, PROOF_RULES, "rehearsal proof index")
    times = {}
    for name, expected in PROOF_RULES.items():
        proof = _document(bundle / "proofs" / f"{name}.json", f"{name} proof", proofs[name])
        _fields(proof, {"schemaVersion", "scope", "name", "observedAt", "facts"}, f"{name} proof")
        _require(type(proof["schemaVersion"]) is int and proof["schemaVersion"] == 1
                 and proof["scope"] == context.scope and proof["name"] == name, f"{name} proof scope differs")
        times[name] = _window(proof["observedAt"], start, finish, name)
        facts = proof["facts"]
        if name == "legacy-inventory":
            found = facts.get("contractIds") if isinstance(facts, dict) else None
            _require(isinstance(found, list) and all(isinstance(item, str) for item in found)
                     and len(found) == len(contracts) and set(found) == contracts,
                     "legacy inventory differs from the mapped contracts")
            expected = {**expected, "contractIds": found}
        if name == "protection":
            expected = {**expected, "qualifiedNodes": context.nodes}
        _fields(facts, expected, f"{name} facts")
        _require(all(type(facts[key]) is type(value) and facts[key] == value for key, value in expected.items()),
                 f"{name} acceptance limits failed")
    _require(max(times[name] for name in ("isolation", "legacy-inventory", "drain")) <= times["legacy-fenced"]
             < times["restore"] < times["sole-handoff"] and times["restore"] <= times["protection"] <= times["sole-handoff"],
             "rehearsal observations do not establish the ordered handoff")
    return times


def _verify_fallback(bundle, pools, expected):
    base = bundle / "fallback"
    manifest = _document(base / "manifest.json", "fallback manifest", expected)
    _fields(manifest, {"schemaVersion", "strategy", "gatewayClass", "releaseSetSha256", "assets", "idAuthorities"},
            "fallback manifest")
    _require(type(manifest["schemaVersion"]) is int and manifest["schemaVersion"] == 1
             and manifest["strategy"] == "cilium-native" and manifest["gatewayClass"] == "cilium"
             and _match(manifest["releaseSetSha256"], HASH), "fallback must be a sealed native release")
    _require(manifest["idAuthorities"] == {name: pool["authority"] for name, pool in pools.items()},
             "fallback must preserve every registered Redis authority")
    _fields(manifest["assets"], FALLBACK_ASSETS, "fallback assets")
    for kind, filename in FALLBACK_ASSETS.items():
        asset = manifest["assets"][kind]
        _fields(asset, {"path", "sha256"}, "fallback asset")
        _require(asset["path"] == filename, "invalid fallback asset path")
        with _read_regular(base / filename, "fallback asset") as stream:
            _require(os.fstat(stream.fileno()).st_size > 0, "fallback asset is empty")
            _digest_binding(asset["sha256"], file_digest(stream, "sha256").hexdigest(), "fallback asset")
    return manifest["releaseSetSha256"]


def _verify_issuance(bundle, context, expected, times):
    proof = _document(bundle / "issuer-recovery.json", "issuer recovery", expected)
    _fields(proof, {"schemaVersion", "scope", "observedAt", "pools"}, "issuer recovery")
    _require(type(proof["schemaVersion"]) is int and proof["schemaVersion"] == 1
             and proof["scope"] == context.scope, "issuer recovery scope differs")
    at = _window(proof["observedAt"], times["restore"], times["sole-handoff"], "issuer recovery")
    pools = proof["pools"]
    _fields(pools, context.pools, "issuer recovery pool inventory")
    _require(bool(pools), "registered ID pools are missing")
    fence_ms = int(times["legacy-fenced"].timestamp() * 1000)
    verification_ms = int(at.timestamp() * 1000)
    for name, pool in pools.items():
        _fields(pool, {"authority", "authorityGeneration", "oldStaticIssuers", "oldWorkers", "redisClusterVerified",
                       "isolatedSynthetic", "historicalUpperMillis", "restoredUpperMillis", "firstNewIdMillis"},
                "issuer recovery pool")
        _require(pool["authority"] == context.pools[name]["authority"] and pool["redisClusterVerified"] is True
                 and pool["isolatedSynthetic"] is True, "issuer recovery authority or isolation differs")
        _require(all(type(pool[key]) is int for key in (
                     "authorityGeneration", "oldStaticIssuers", "oldWorkers", "historicalUpperMillis",
                     "restoredUpperMillis", "firstNewIdMillis")), "issuer recovery counters are invalid")
        _require(pool["authorityGeneration"] > 0 and pool["oldStaticIssuers"] == 0 and pool["oldWorkers"] == 0,
                 "issuer recovery still has an unfenced legacy owner")
        history, restored, first = (pool[key] for key in
                                    ("historicalUpperMillis", "restoredUpperMillis", "firstNewIdMillis"))
        _require(SNOWFLAKE_EPOCH <= history <= restored < first <= verification_ms and fence_ms <= first,
                 "issuer recovery watermark regressed or was not exceeded")


def _verify_browser(bundle, context, expected, intent_digest, report):
    base = bundle / "browser"
    manifest_bytes = _bytes(base / "manifest.json", "browser runner manifest", 128 * 1024)
    manifest = _json(manifest_bytes, "browser runner manifest")
    _require(manifest.get("runId") == context.scope["runId"], "browser runner belongs to another run")
    binding = {"schemaVersion": 1, "scope": "DIRECT_CILIUM_BROWSER", "status": "PASSED",
               "runId": context.scope["runId"], "manifestSha256": sha256(manifest_bytes).hexdigest()}
    start, finish = (parse_utc(report[field]) for field in ("startedAt", "finishedAt"))
    intent = _document(base / "intent.json", "browser runner intent", intent_digest)
    _require(intent.get("runId") == binding["runId"] and intent.get("manifestSha256") == binding["manifestSha256"]
             and intent.get("caseSet") == "full", "browser runner intent differs")
    start = _window(intent.get("startedAt"), start, finish, "browser runner intent")
    index = _document(base / "browser-cilium-direct.json", "browser index", expected)
    _require(all(case["proofSha256"] == expected for case in report["cases"]),
             "TEST-012 does not bind to the browser index")

    def check_scope(proof):
        _require(all(type(proof.get(key)) is type(value) and proof.get(key) == value
                     for key, value in binding.items()), "browser evidence scope differs")
        timestamps = ("completedAt", "recordedAt", "observedAt", "executedAt")
        observed = next((proof[stamp] for stamp in timestamps if stamp in proof), None)
        return _window(observed, start, finish, "browser")

    complete = check_scope(index)
    cases = index.get("cases")
    _require(isinstance(cases, list) and len(cases) == len(BROWSER_IDS), "incomplete browser case index")
    seen = set()
    for case in cases:
        _fields(case, {"caseId", "path", "sha256"}, "browser case reference")
        case_id = case["caseId"]
        _require(isinstance(case_id, str) and case_id in BROWSER_IDS and case_id not in seen,
                 "unknown or repeated browser case")
        seen.add(case_id)
        filename = "browser-cilium-" + case_id.lower().replace("_", "-") + ".json"
        _require(case["path"] == filename, "invalid browser case path")
        proof = _document(base / filename, "browser case", case["sha256"])
        _require(proof.get("caseId") == case_id and check_scope(proof) <= complete, "browser case does not match its index")


def verify_cutover(context, acceptance_dir, contract_map, bundle, trust):
    """Recompute staging eligibility from the signed bundle and current Step 57 reports."""
    bundle = Path(bundle)
    payload = _bytes(bundle / "rehearsal.json", "rehearsal manifest")
    _verify_signatures(bundle, payload, trust)
    document = _json(payload, "rehearsal manifest")
    _fields(document, {"schemaVersion", "scope", "mode", "phaseJournalSha256", "startedAt", "finishedAt",
                       "acceptanceSha256", "contractMapSha256", "proofs", "browserIndexSha256",
                       "browserIntentSha256", "fallbackSha256", "idRecoverySha256"}, "rehearsal manifest")
    _require(type(document["schemaVersion"]) is int and document["schemaVersion"] == 1
             and document["scope"] == context.scope and document["mode"] == "staging"
             and document["phaseJournalSha256"] == context.journal_sha256,
             "rehearsal belongs to another target, run, or phase journal")
    start = parse_utc(document["startedAt"])
    finish = _window(document["finishedAt"], start, context.now, "rehearsal")
    reports = _all_accepted(acceptance_dir, context, document["acceptanceSha256"])
    _require(start >= max(parse_utc(report["finishedAt"]) for report in reports.values()),
             "rehearsal started before acceptance completed")
    contracts = _contract_map(contract_map, document["contractMapSha256"])
    times = _verify_proofs(bundle, context, document["proofs"], contracts, start, finish)
    fallback = _verify_fallback(bundle, context.pools, document["fallbackSha256"])
    _verify_issuance(bundle, context, document["idRecoverySha256"], times)
    _verify_browser(bundle, context, document["browserIndexSha256"], document["browserIntentSha256"],
                    reports["TEST-012"])
    return {"schemaVersion": 1, "result": "REHEARSED", "scope": context.scope,
            "rehearsalSha256": sha256(payload).hexdigest(), "fallbackReleaseSetSha256": fallback}


def verify_suite(context, acceptance_dir, suite):
    reports, digests, rejected = read_evidence(acceptance_dir)
    selected = SUITES[suite]
    results = evaluate({test_id: reports[test_id] for test_id in selected if test_id in reports}, context)
    failures = [test_id for test_id in selected if test_id in rejected or results[test_id]["status"] != "PASS"]
    _require(not failures, "suite evidence is missing or failed: " + ", ".join(failures))
    return {"schemaVersion": 1, "result": "VERIFIED_SUITE", "suite": suite, "scope": context.scope,
            "phaseJournalSha256": context.journal_sha256,
            "acceptanceSha256": {test_id: digests[test_id] for test_id in selected}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--context", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--not-before", required=True)
    parser.add_argument("--artifact-dir", type=Path, default=Path(".private/artifacts"))
    parser.add_argument("--acceptance", type=Path, required=True)
    parser.add_argument("--contract-map", type=Path)
    parser.add_argument("--suite", choices=SUITES)
    for role in ROLES:
        parser.add_argument(f"--{role}-key", type=Path)
        parser.add_argument(f"--{role}-key-sha256")
    args = parser.parse_args()
    trust = {"network": (args.network_key, args.network_key_sha256), "dba": (args.dba_key, args.dba_key_sha256)}
    if not args.suite and (not args.contract_map or not all(path and digest for path, digest in trust.values())):
        parser.error("rehearsal requires the contract map and both independently trusted owner keys")
    if args.suite and (args.contract_map or any(path or digest for path, digest in trust.values())):
        parser.error("--suite applies only to current acceptance evidence")
    root = Path.cwd().resolve()
    try:
        context = load_context(root, args.artifact_dir, args.context, args.run_id, parse_utc(args.not_before),
                               datetime.now(timezone.utc))
        if args.suite:
            result = verify_suite(context, args.acceptance, args.suite)
        else:
            result = verify_cutover(context, args.acceptance, args.contract_map,
                                    root / ".private/staging" / context.scope["runId"] / "cutover", trust)
    except CutoverError as exc:
        parser.exit(1, f"BLOCKED: {exc}\n")
    except (OSError, ValueError, TypeError, KeyError, RuntimeError):
        parser.exit(1, "BLOCKED: rehearsal or registered staging input could not be verified\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
