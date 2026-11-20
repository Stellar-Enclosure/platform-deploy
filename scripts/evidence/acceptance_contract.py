"""Bounded observations and required cases for a staging acceptance report."""

from datetime import datetime, timezone
import math
import re
from uuid import UUID


TEST_IDS = tuple(f"TEST-{index:03d}" for index in range(1, 17))
OWNERS = dict(zip(TEST_IDS, (
    "yuheng-service", "yuheng-service", "yuheng-service", "tianquan-jianshen-service",
    "Stellar-Enclosure-Components", "tianshu-service", "tianshu-service", "tianji-service",
    "platform-deploy", "platform-deploy", "yuheng-service", "portal", "yuheng-service",
    "platform-deploy", "platform-deploy", "Stellar-Enclosure-Components",
)))
YUHENG = "platform-system/yuheng-publisher"
TIANSHU = "platform-system/tianshu-config"
SHOUBING = "permission-prod/tianquan-shoubing-stable"
JIANSHEN = "permission-prod/tianquan-jianshen"
KNOWLEDGE = "apps-prod/yaoguang-stable"
AGENT = "apps-prod/tianji-agent-api"
REQUIRED_WORKLOADS = dict(zip(TEST_IDS, (
    (YUHENG, KNOWLEDGE), (YUHENG, KNOWLEDGE), (YUHENG, KNOWLEDGE, SHOUBING),
    (JIANSHEN, SHOUBING, "permission-prod/tianquan-shoubing-canary"), (SHOUBING, "permission-prod/tianquan-shoubing-canary"),
    (TIANSHU, "platform-system/tianshu-config-publisher", "platform-system/tianshu-observer"),
    (TIANSHU, SHOUBING, KNOWLEDGE), (AGENT, "platform-prod/tianshu-admin-stable"),
    (YUHENG, "apps-prod/tianji-flowable-worker", TIANSHU), (),
    ("platform-prod/tianshu-admin-stable", YUHENG, "apps-prod/mcp-access-service", AGENT),
    (KNOWLEDGE, SHOUBING, AGENT, "apps-prod/tianji-process-api"),
    (KNOWLEDGE, "apps-prod/yaoguang-canary", SHOUBING, "permission-prod/tianquan-shoubing-canary"),
    (KNOWLEDGE, SHOUBING, JIANSHEN), (KNOWLEDGE, SHOUBING),
    (SHOUBING, "permission-prod/tianquan-shoubing-canary"),
)))
POSITIVE = range(1, 2**63)
ONE_RETRY = range(0, 2)


def case(outcome, **facts):
    return outcome, facts


def edge_rejected():
    return case("rejected", handlerHits=0)


def guarded(outcome, handler_hits):
    return case(outcome, handlerHits=handler_hits, originalDestinationChecked=True,
                policyVerdictRecorded=True, socketObserved=True)


def wire(path):
    if path.startswith("cross-"):
        return case("encrypted", ciphertextPackets=POSITIVE, plainMarkers=0,
                    txDelta=POSITIVE, rxDelta=POSITIVE, handshakeFresh=True, interfaceRecorded=True)
    return case("same-node", handlerHits=POSITIVE, plainMarkers=POSITIVE, interfaceRecorded=True)


CASE_RULES = {
    "TEST-001": {
        "unpublished": edge_rejected(), "exact-get": case("served", handlerHits=1, approvedHandler=True),
        "wrong-method": edge_rejected(), "wrong-host": edge_rejected(), "wrong-path": edge_rejected(),
        "case-mismatch": edge_rejected(), "encoded-separator": edge_rejected(),
        "trailing-slash": edge_rejected(), "namespace-conflict": case("rejected", attachedOwners=1, handlerHits=0),
    },
    "TEST-002": {
        "publish-close": case("closed", postCloseHits=0),
        **{name: case("fenced", reopenedRoutes=0) for name in (
            "old-release", "retry-replay", "rollback-replay", "patch-response-lost", "leader-change", "recreated-uid")},
        "cluster-unavailable": case("unavailable", falseConvergences=0),
        "withdrawn-terminal": case("withdrawn", reattachments=0),
        "idempotent-intent": case("deduplicated", intents=1),
        "sse-and-ws-drain": case("closed", revokedSessions=POSITIVE, postRevokeEvents=0),
    },
    "TEST-003": {
        "unique-vip": case("served", validEdgeCertificates=1, activeVips=1, publicApplicationTlsListeners=0),
        "frontend-h1-h2": case("terminated-at-edge", http1=POSITIVE, http2=POSITIVE, plaintextH1Backends=POSITIVE),
        "invalid-identity": case("rejected", httpStatus=401, handlerHits=0),
        "insufficient-grant": case("rejected", httpStatus=403, handlerHits=0),
        "authority-unavailable": case("unavailable", httpStatus=503, handlerHits=0),
        "world-management": edge_rejected(), "shared-ingress-management": edge_rejected(),
        "certificate-handoff": case("verified", otherEntrypoints=0, servedAfterHandoff=POSITIVE),
    },
    "TEST-004": {
        "same-channel-unary": case("served", methods=2, channels=1, h2c=True, upstreamAttempts=POSITIVE),
        "unknown-method": case("rejected", businessHits=0, sdkRetries=0),
        "no-endpoint": case("unavailable", businessHits=0, retriesBeyondPolicy=0),
        "pod-replacement": case("verified", previousUnavailableHits=0),
        "deadline": case("deadline", retriesBeyondDeadline=0, budgetRecorded=True),
        "cancel": case("cancelled", postCancelAttempts=0),
        "approved-query-retry": case("verified", sdkRetries=ONE_RETRY, envoyRetries=0),
        "unapproved-retry": case("rejected", sdkRetries=0, envoyRetries=0),
        "lost-result": case("verified", duplicateEffects=0, attemptsCorrelated=True),
        "response-already-started": case("verified", sdkRetries=0, envoyRetries=0),
        "hedge-headers": case("verified", extraAttempts=0, retryControlHeadersForwarded=0),
    },
    "TEST-005": {
        "concurrent-versions": case("deduplicated", versions=2, replicas=range(2, 129), charges=1, physicalAttempts=POSITIVE),
        "logical-id-content-conflict": case("rejected", extraCharges=0),
        "quota-exhausted": case("throttled", meteredEffects=0),
        "quota-store-unavailable": case("rejected", meteredEffects=0),
        "expiry-and-replay": case("verified", duplicateCharges=0),
    },
    "TEST-006": {
        "publish-zero-then-scale": case("ready", initialReplicas=0, currentReceipts=POSITIVE),
        "hot-add-remove": case("applied", restarts=0, appliedReceipts=POSITIVE),
        "invalid-hot": case("kept-previous", overwrittenSnapshots=0),
        "mixed-baseline": case("ready", baselineMismatches=0, currentReceipts=POSITIVE),
        "secret-reference": case("verified", secretPlaintextIncidents=0),
    },
    "TEST-007": {
        **{name: case("verified", unauthorizedApplications=0) for name in (
            "oauth-rotation", "pod-rotation", "revocation-authority-outage", "cold-start",
            "offline-expiry", "late-receipt", "container-restart", "damaged-lkg", "sequence-conflict",
            "environment-mismatch")},
        "revoke-lkg-forbidden": case("rejected", httpStatus=403, unauthorizedApplications=0),
    },
    "TEST-008": {
        "cross-scope-reference": case("rejected", wrongScopeExecutions=0),
        "pinned-run-and-resume": case("verified", exactDigestMatches=POSITIVE, activeFallbacks=0),
        "missing-history": case("rejected", activeFallbacks=0),
        "mcp-call-revocation": case("rejected", unauthorizedToolCalls=0),
    },
    "TEST-009": {
        "maintenance-freeze": case("fenced", overlappingWriters=0, legacyClaims=0),
        "import-reconcile": case("verified", unresolvedDifferences=0),
        "snapshot-restore": case("verified", unresolvedDifferences=0),
        "pending-task-resumption": case("verified", duplicateEffects=0),
        "admin-down-dataplane-up": case("served", runningAdminPods=0, businessSuccesses=POSITIVE),
        "quiesce-protocol-streams": case("verified", unresolvedStreams=0),
        "legacy-session-reauth": case("verified", oldSessionAccepted=0, userLogins=POSITIVE),
    },
    "TEST-010": {
        "cilium-inventory": case("verified", networkPlanes=1, extraGatewayClasses=0, ingressObjects=0),
        "plaintext-app-inventory": case("verified", appTlsListeners=0, appCertificateMounts=0, oldProxyProcesses=0),
        "native-config-inventory": case("verified", legacyDdcClients=0, uncontrolledCredentialRefs=0),
        "machine-id-inventory": case("verified", staticIdIssuers=0, unauthorizedAuthorityRefs=0),
    },
    "TEST-011": {
        "mcp-import-deduplication": case("verified", unresolvedConflicts=0, duplicateDefinitions=0),
        "single-definition-owner": case("verified", definitionWriters=1, digestMismatches=0),
        "tool-version-snapshot": case("verified", unexpectedTools=0, historicalRunFailures=0),
        "remote-schema-drift": case("rejected", unintendedToolCalls=0),
        "native-versus-mapped": case("verified", rawNativeProxyHops=0, adapterMappings=POSITIVE),
        "tool-disable-isolation": case("verified", disabledToolCalls=0, otherToolCalls=POSITIVE),
        "public-url-closed": case("verified", northHandlerHits=0, authorizedInternalCalls=POSITIVE),
        "wrong-audience-and-rollback": case("rejected", unauthorizedToolCalls=0),
    },
    "TEST-012": {
        "embedded-and-standalone-login": case("verified", realBrowser=True, oldEdgePods=0, successfulLogins=POSITIVE),
        "rest-two-resources": case("verified", authorizedResources=2, serviceIdentityVerified=True),
        "sse-resume": case("verified", duplicateRuns=0, firstFrames=POSITIVE, resumedEvents=POSITIVE),
        "expiry-reauthorize": case("verified", reauthorized=POSITIVE, writeReplays=0),
        "wrong-audience-and-tenant": case("rejected", unauthorizedResources=0),
        "switch-tenant": case("verified", oldTenantEvents=0),
        "two-logout-modes": case("verified", modes=2, postLogoutEvents=0),
        "browser-credential-boundary": case("verified", leakedClientSecrets=0, issuedRefreshTokens=0, proxyCookieHops=0),
    },
    "TEST-013": {
        "stable-only-method": case("verified", canaryHits=0, stableHits=POSITIVE),
        "eligible-round-robin": case("verified", eligibleEndpoints=range(2, 129), unobservedEligibleEndpoints=0,
                                     configuredRoundRobin=True),
        "backend-removed": case("verified", oldBackendHits=0, allReachableNodesAcked=True),
        "backend-empty": case("unavailable", unauthorizedFailovers=0, extraAttempts=0),
        "stream-stays-on-original-backend": case("verified", migratedStreams=0, activeStreams=POSITIVE),
        "backpressure": case("verified", overloadOutcomes=POSITIVE, extraAttempts=0),
    },
    "TEST-014": {
        **{f"{placement}-front": guarded("served", POSITIVE) for placement in ("same", "cross")},
        **{f"{placement}-{shortcut}": guarded("rejected", 0) for placement in ("same", "cross")
           for shortcut in ("pod-ip", "version-service", "alias")},
        **{name: guarded("rejected", 0) for name in (
            "wrong-service-account", "wrong-domain", "wrong-namespace", "wrong-port",
            "egress-disallowed-name", "egress-disallowed-ip", "guard-partition")},
        **{f"{target}-allowed-cidr": case("served", firewallDecisionRecorded=True, sourcePreserved=True)
           for target in ("vip", "api", "management", "postgres", "redis")},
        **{f"{target}-denied-cidr": case("rejected", firewallDecisionRecorded=True, handlerHits=0)
           for target in ("vip", "api", "management", "postgres", "redis")},
    },
    "TEST-015": {
        **{path: wire(path) for path in ("cross-pod", "cross-gamma", "cross-northbound",
                                        "same-pod", "same-gamma", "same-northbound")},
        "peer-loss": case("isolated", plaintextFallbacks=0, unsafeHandlerHits=0),
        "node-migration": case("reverified", verifiedEncryptedPaths=POSITIVE, plaintextFallbacks=0),
    },
    "TEST-016": {
        "scale-zero": case("verified", previousReplicas=0, authorizedIssuers=POSITIVE),
        "rolling": case("verified", stableIssuers=POSITIVE, canaryIssuers=POSITIVE, maximumSurgeChecked=True),
        "shared-pool-hpa": case("verified", distinctApps=range(2, 257), matchingScope=True, peakChecked=True),
        "full-capacity": case("rejected", occupiedSlots=1024, overflowIssuers=0),
        "owner-conflict": case("fenced", newIds=0, newClaims=0),
        "lease-expired": case("fenced", newIds=0, newClaims=0),
        "old-pod-survives": case("fenced", newIds=0, newClaims=0, oldPodStillRunning=True),
        "replica-failover": case("verified", duplicateIds=0, overlappingOwners=0),
        "reply-loss-and-replay": case("verified", duplicateIds=0, overlappingOwners=0),
        "clock-rollback": case("fenced", newIds=0, repeatedWatermarks=0),
        "pause-after-expiry": case("fenced", newIds=0, newClaims=0),
        "redis-cluster-contract": case("verified", sameSlotKeys=True, approvedAcl=True, componentRevisionBound=True),
        "historical-watermark": case("verified", fencedPredecessors=POSITIVE, regressedWatermarks=0),
    },
}

PROTOCOLS = ("grpc-unary", "internal-http", "north-http")
WINDOWS = ("stable-before", "weighted", "stable-after")
MODES = ("single", "comparison")
COUNTERS = {"attempted", "failed", "overloaded", "logicalCalls", "envoyAttempts", "sdkRetries", "connections"}
VERSION = re.compile(r"[a-f0-9]{40}")
IMAGE_DIGEST = re.compile(r"sha256:[a-f0-9]{64}")
HASH = re.compile(r"[a-f0-9]{64}")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,127}")
NODE = re.compile(r"[a-z0-9][a-z0-9.-]{0,251}")
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z")
WORKLOAD = re.compile(r"[a-z0-9][a-z0-9-]{0,62}/[a-z0-9][a-z0-9.-]{0,251}")
SCOPE_KEYS = {"schemaVersion", "environment", "context", "clusterUid", "runId", "releaseSetSha256"}
BASE_KEYS = {"schemaVersion", "scope", "mode", "phaseJournalSha256", "testId", "result",
             "source", "nodes", "workloads", "cases", "startedAt", "finishedAt"}
UID_PATH_CASES = {"TEST-014": {f"{placement}-{case}" for placement in ("same", "cross")
                              for case in ("front", "pod-ip", "version-service", "alias")},
                  "TEST-015": {name for name in CASE_RULES["TEST-015"] if name.startswith(("same-", "cross-"))}}
SNOWFLAKE_EPOCH = 1_767_225_600_000


class ContractError(ValueError):
    """A report contains unsupported or unpublishable data."""


def _require(condition, message):
    if not condition:
        raise ContractError(message)


def _keys(record, keys, message):
    _require(isinstance(record, dict) and set(record) == keys, message)


def _format(value, pattern):
    return isinstance(value, str) and bool(pattern.fullmatch(value))


def _uid(value):
    try:
        key = UUID(value)
        return key.int != 0 and str(key) == value
    except (ValueError, AttributeError, TypeError):
        return False


def _counter(value):
    return type(value) is int and 0 <= value < 2**63


def parse_utc(value):
    _require(_format(value, TIMESTAMP), "timestamps require ISO 8601 UTC with Z")
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00").astimezone(timezone.utc)
    except ValueError as exc:
        raise ContractError("invalid UTC timestamp") from exc


def _facts_shape(test_id, cases):
    _require(isinstance(cases, list) and len(cases) <= len(CASE_RULES[test_id]), "invalid evidence cases")
    seen = set()
    for item in cases:
        _require(isinstance(item, dict) and _format(item.get("name"), ID), "invalid evidence case")
        name = item["name"]
        _require(name in CASE_RULES[test_id] and name not in seen, "unknown or duplicate evidence case")
        seen.add(name)
        path = name in UID_PATH_CASES.get(test_id, ())
        expected_keys = {"name", "outcome", "proofSha256", "facts"} | ({"placement"} if path else set())
        _keys(item, expected_keys, "invalid evidence case fields")
        _require(_format(item["outcome"], ID) and _format(item["proofSha256"], HASH), "invalid case provenance")
        _, expected = CASE_RULES[test_id][name]
        facts = item["facts"]
        _keys(facts, set(expected), "unexpected or missing case counters")
        for key, example in expected.items():
            value = facts[key]
            valid = type(value) is bool if type(example) is bool else _counter(value)
            _require(valid, "invalid case counter type")
        if path:
            placement = item["placement"]
            _keys(placement, {"sourceNode", "destinationNode", "identitySha256"}, "invalid probe placement")
            _require(all(_format(placement[key], NODE) for key in ("sourceNode", "destinationNode"))
                     and _format(placement["identitySha256"], HASH), "invalid probe placement identifiers")


def _window_shape(windows):
    _require(isinstance(windows, list) and len(windows) <= 18, "invalid GAMMA window count")
    for window in windows:
        _keys(window, COUNTERS | {"protocol", "phase", "mode", "generation", "method", "routeUid",
                                  "traceSha256", "nodeAcks", "pods"}, "invalid GAMMA window fields")
        _require(window["protocol"] in PROTOCOLS and window["mode"] in MODES and window["phase"] in WINDOWS,
                 "unknown GAMMA window")
        _require(all(_counter(window[key]) for key in COUNTERS | {"generation"})
                 and _format(window["method"], ID) and _uid(window["routeUid"])
                 and _format(window["traceSha256"], HASH), "invalid GAMMA window provenance")
        acks, pods = window["nodeAcks"], window["pods"]
        _require(isinstance(acks, dict) and all(_format(node, NODE) and _counter(gen) for node, gen in acks.items()),
                 "invalid node acknowledgements")
        _require(isinstance(pods, list) and 0 < len(pods) <= 1024, "invalid GAMMA Pod samples")
        for pod in pods:
            _keys(pod, {"podUid", "node", "version", "count"}, "invalid GAMMA Pod sample fields")
            _require(_uid(pod["podUid"]) and _format(pod["node"], NODE)
                     and pod["version"] in ("stable", "canary") and _counter(pod["count"]),
                     "invalid GAMMA Pod sample")


def _issuer_shape(issuers):
    _require(isinstance(issuers, list) and len(issuers) <= 2048, "invalid ID issuer inventory")
    for issuer in issuers:
        _keys(issuer, {"pool", "authority", "workload", "node", "podUid", "slot", "phase",
                       "priorUpperMillis", "ids"}, "invalid ID issuer fields")
        _require(all(_format(issuer[key], ID) for key in ("pool", "authority"))
                 and _format(issuer["node"], NODE) and _format(issuer["workload"], WORKLOAD)
                 and _uid(issuer["podUid"]) and _counter(issuer["slot"]) and issuer["slot"] < 1024
                 and issuer["phase"] in ("overlap", "recovered") and _counter(issuer["priorUpperMillis"]),
                 "invalid ID issuer identity or scope")
        values = issuer["ids"]
        _require(isinstance(values, list) and values and all(
            isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,18}", value)
            and int(value) < 2**63 for value in values), "ID samples must contain full decimal Snowflake IDs")


def validate_report(record):
    """Check exact safe fields. Semantic outcomes are evaluated separately."""
    _require(isinstance(record, dict) and type(record.get("schemaVersion")) is int and record["schemaVersion"] == 2,
             "unsupported acceptance report schema")
    test_id = record.get("testId")
    _require(isinstance(test_id, str) and test_id in TEST_IDS, "unknown acceptance test")
    detail = {"TEST-013": "windows", "TEST-016": "issuers"}.get(test_id)
    _keys(record, BASE_KEYS | ({detail} if detail in record else set()), "unknown or missing acceptance report fields")
    _require(record["mode"] in ("staging", "fixture")
             and record["result"] in ("PASS", "FAIL", "BLOCKED", "UNEXECUTED"), "invalid acceptance mode or result")
    scope = record["scope"]
    _keys(scope, SCOPE_KEYS, "invalid staging acceptance scope")
    _require(type(scope["schemaVersion"]) is int and scope["schemaVersion"] == 1
             and scope["environment"] == "staging" and _format(scope["context"], ID)
             and _uid(scope["clusterUid"]) and _uid(scope["runId"]) and _format(scope["releaseSetSha256"], HASH)
             and _format(record["phaseJournalSha256"], HASH), "invalid staging scope or journal digest")
    _require(parse_utc(record["startedAt"]) <= parse_utc(record["finishedAt"]), "invalid acceptance time window")
    source = record["source"]
    _keys(source, {"repository", "revision"}, "invalid evidence owner fields")
    _require(_format(source["repository"], ID) and _format(source["revision"], VERSION), "invalid evidence owner")
    nodes, workloads = record["nodes"], record["workloads"]
    _require(isinstance(nodes, dict) and all(_format(node, NODE) and _uid(uid) for node, uid in nodes.items()),
             "invalid evidence node inventory")
    _require(isinstance(workloads, dict), "invalid evidence workload inventory")
    for name, artifact in workloads.items():
        _keys(artifact, {"imageDigest", "sourceCommit"}, "invalid workload evidence fields")
        _require(_format(name, WORKLOAD) and _format(artifact["imageDigest"], IMAGE_DIGEST)
                 and _format(artifact["sourceCommit"], VERSION), "invalid workload evidence digest")
    _facts_shape(test_id, record["cases"])
    if "windows" in record:
        _window_shape(record["windows"])
    if "issuers" in record:
        _issuer_shape(record["issuers"])
    return record


class IncompleteEvidence(ValueError):
    """The report lacks an observation needed to make a decision."""


class FailedObservation(ValueError):
    """The reported observation failed its acceptance condition."""


def _expect(condition, message):
    if not condition:
        raise FailedObservation(message)


def verify_cases(record):
    test_id = record["testId"]
    rules = CASE_RULES[test_id]
    if len(record["cases"]) != len(rules):
        raise IncompleteEvidence("required cases are missing")
    paths = {}
    for item in record["cases"]:
        name = item["name"]
        outcome, required_facts = rules[name]
        _expect(item["outcome"] == outcome, f"{name} outcome differs")
        for metric, expected in required_facts.items():
            observed = item["facts"][metric]
            match = observed in expected if isinstance(expected, range) else observed == expected
            _expect(match, f"{name} counter differs: {metric}")
        if "placement" in item:
            path = item["placement"]
            source, destination = path["sourceNode"], path["destinationNode"]
            _expect(source in record["nodes"] and destination in record["nodes"], "unregistered probe node")
            _expect((source == destination) == name.startswith("same-"), f"{name} placement differs")
            paths[name] = path
    if test_id == "TEST-014":
        for placement in ("same", "cross"):
            front = paths[f"{placement}-front"]
            for shortcut in ("pod-ip", "version-service", "alias"):
                _expect(paths[f"{placement}-{shortcut}"] == front, "front and shortcut probe scopes differ")
        _expect(paths["same-front"]["identitySha256"] == paths["cross-front"]["identitySha256"],
                "same-node and cross-node probe identities differ")


def _wilson(successes, attempts):
    z = 1.95996398454
    rate = successes / attempts
    denominator = 1 + z**2 / attempts
    center = (rate + z**2 / (2 * attempts)) / denominator
    margin = z * math.sqrt(rate * (1 - rate) / attempts + z**2 / (4 * attempts**2)) / denominator
    return max(0, center - margin), min(1, center + margin)


def verify_gamma(windows, nodes):
    observed = {(item["protocol"], item["phase"], item["mode"]): item for item in windows}
    required = {(protocol, phase, mode) for protocol in PROTOCOLS for phase in WINDOWS for mode in MODES}
    _expect(len(observed) == len(windows), "duplicate GAMMA window")
    if set(observed) != required:
        raise IncompleteEvidence("required GAMMA windows are missing")
    _expect(len({item["traceSha256"] for item in windows}) == len(windows), "reused GAMMA trace")
    intervals = []
    for protocol in PROTOCOLS:
        baseline = observed[protocol, WINDOWS[0], MODES[0]]
        previous_generation = 0
        for phase in WINDOWS:
            generation = observed[protocol, phase, MODES[0]]["generation"]
            _expect(generation > previous_generation, "GAMMA generation did not advance")
            previous_generation = generation
            for mode in MODES:
                window = observed[protocol, phase, mode]
                _expect(window["routeUid"] == baseline["routeUid"] and window["method"] == baseline["method"],
                        "GAMMA matched method or route changed")
                _expect(window["generation"] == generation
                        and window["nodeAcks"] == dict.fromkeys(nodes, generation), "GAMMA node ACKs are stale or incomplete")
                _expect(all(window[key] == 10_000 for key in ("attempted", "logicalCalls", "envoyAttempts"))
                        and all(window[key] == 0 for key in ("failed", "overloaded", "sdkRetries")),
                        "GAMMA counts include failures, retries, or missing attempts")
                connections = window["connections"]
                _expect(connections == 1 if mode == "single" else connections >= 2,
                        "GAMMA downstream connections do not match the sample mode")
                pods = window["pods"]
                _expect(len({pod["podUid"] for pod in pods}) == len(pods)
                        and all(pod["node"] in nodes for pod in pods)
                        and sum(pod["count"] for pod in pods) == 10_000, "GAMMA upstream Pod samples are inconsistent")
                canary = sum(pod["count"] for pod in pods if pod["version"] == "canary")
                _expect(400 <= canary <= 600 if phase == "weighted" else canary == 0,
                        "GAMMA observed weight is outside the acceptance range")
                lower, upper = _wilson(canary, 10_000)
                intervals.append({"protocol": protocol, "phase": phase, "mode": mode,
                                  "canaryHits": canary, "lower": lower, "upper": upper})
    return intervals


def verify_issuers(issuers, report, pools):
    if not issuers:
        raise IncompleteEvidence("ID issuance samples are missing")
    ids_seen = set()
    pods_seen = set()
    previous = {}
    recovered = {}
    overlap = {}
    first_ms = int(parse_utc(report["startedAt"]).timestamp() * 1000)
    last_ms = int(parse_utc(report["finishedAt"]).timestamp() * 1000)
    for issuer in issuers:
        pool = pools.get(issuer["pool"])
        workload = issuer["workload"]
        _expect(pool is not None and issuer["authority"] == pool["authority"] and workload in pool["members"],
                "ID samples name an unregistered issuer or Redis authority")
        _expect(workload in report["workloads"] and issuer["node"] in report["nodes"]
                and issuer["podUid"] not in pods_seen, "ID issuer Pod provenance is missing or repeated")
        pods_seen.add(issuer["podUid"])
        slot = issuer["slot"]
        key = (issuer["pool"], slot)
        timestamps = []
        for value in issuer["ids"]:
            numeric = int(value)
            issued_ms = SNOWFLAKE_EPOCH + (numeric >> 22)
            sampled_id = (issuer["pool"], numeric)
            _expect(sampled_id not in ids_seen and ((numeric >> 12) & 1023) == slot,
                    "duplicate ID in the pool or wrong Snowflake slot")
            _expect(first_ms <= issued_ms <= last_ms, "ID sample is outside the report time window")
            ids_seen.add(sampled_id)
            timestamps.append(issued_ms)
        upper = issuer["priorUpperMillis"]
        if issuer["phase"] == "recovered":
            _expect(upper > 0 and min(timestamps) > upper, "reused slot did not exceed its prior watermark")
            recovered.setdefault(key, []).append(upper)
        else:
            _expect(upper == 0 and key not in previous, "overlapping issuers claimed the same pool and slot")
            previous[key] = max(timestamps)
            overlap.setdefault(issuer["pool"], set()).add(workload)
    if not recovered or not any(len(roles) >= 2 for roles in overlap.values()):
        raise IncompleteEvidence("ID overlap and recovered-slot samples are both required")
    for key, bounds in recovered.items():
        if key not in previous:
            raise IncompleteEvidence("reused ID slot lacks predecessor samples")
        _expect(len(bounds) == 1 and previous[key] <= bounds[0], "predecessor samples exceed the reuse watermark")
