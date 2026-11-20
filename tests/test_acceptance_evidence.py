from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from uuid import uuid4

import test_staging_runner
from scripts.checks.accept_release_evidence import AcceptanceContext, evaluate, load_context, read_evidence
from scripts.evidence.acceptance_contract import (
    CASE_RULES, OWNERS, REQUIRED_WORKLOADS, SNOWFLAKE_EPOCH, TEST_IDS, UID_PATH_CASES,
)
from scripts.evidence.scrub import EvidenceError, publish, sanitize


def digest(value):
    return sha256(value.encode("utf-8")).hexdigest()


NODES = {"node-a": "cc8bbbc0-041d-412d-9e66-2e1ccadb001a",
         "node-b": "cc8bbbc0-041d-412d-9e66-2e1ccadb001b"}
CUT = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
NOW = datetime(2026, 11, 20, 15, tzinfo=timezone.utc)
ISSUANCE_MS = int(CUT.timestamp() * 1000) + 1_000
SCOPE = {"schemaVersion": 1, "environment": "staging", "context": "stellar-staging-test",
         "runId": "7f1e9b64-0b9c-4269-881d-abb6850746dd",
         "clusterUid": "054f8796-7978-4021-9cba-1ea4f1e7ea41", "releaseSetSha256": digest("release")}
WORKLOADS = {}
for key in {item for required in REQUIRED_WORKLOADS.values() for item in required}:
    WORKLOADS[key] = {"imageDigest": "sha256:" + digest(key), "sourceCommit": "1" * 40}
ISSUERS = ("permission-prod/tianquan-shoubing-stable", "permission-prod/tianquan-shoubing-canary")
POOLS = {"shared-id": {"authority": "redis-cluster-staging", "members": ISSUERS}}
CONTEXT = AcceptanceContext(SCOPE, digest("phases"), NODES, WORKLOADS, POOLS, CUT, NOW)


class AcceptanceEvidenceTest(unittest.TestCase):
    def test_distinguishes_missing_blocked_failed_and_verified_reports(self):
        reports = {"TEST-001": record("TEST-001"), "TEST-002": record("TEST-002", "BLOCKED"),
                   "TEST-003": record("TEST-003", "FAIL")}
        result = evaluate(reports, CONTEXT)
        self.assertEqual(result["TEST-001"]["status"], "PASS")
        self.assertEqual(result["TEST-002"]["status"], "BLOCKED")
        self.assertEqual(result["TEST-003"]["status"], "FAIL")
        self.assertEqual(result["TEST-016"]["status"], "UNEXECUTED")
        self.assertEqual(set(result), set(TEST_IDS))

    def test_public_report_shape_is_exact_and_refuses_sensitive_data(self):
        report = record("TEST-003")
        self.assertEqual(sanitize(report), report)
        for field, value in (("token", "synthetic"), ("extra", "synthetic"),
                             ("extra", {"raw": "Bearer synthetic"})):
            with self.subTest(field=field), self.assertRaises(EvidenceError):
                sanitize({**report, field: value})
        changed = deepcopy(report)
        changed["cases"][0]["facts"]["cookie"] = "synthetic"
        with self.assertRaises(EvidenceError):
            sanitize(changed)

    def test_scrub_keeps_v2_content_and_leaves_v1_behavior_available(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "raw"
            source.mkdir()
            report = record("TEST-001")
            (source / "TEST-001.json").write_text(json.dumps(report), encoding="utf-8")
            target = Path(temp) / "checked"
            self.assertEqual(publish(source, target), 1)
            self.assertEqual(json.loads((target / "TEST-001.json").read_bytes()), report)

    def test_cannot_mix_releases_roles_or_time_windows(self):
        for change in ("release", "journal", "image", "expired", "future", "fixture", "owner"):
            with self.subTest(change=change):
                report = record("TEST-003")
                if change == "release":
                    report["scope"]["releaseSetSha256"] = digest("different release")
                elif change == "journal":
                    report["phaseJournalSha256"] = digest("different journal")
                elif change == "image":
                    next(iter(report["workloads"].values()))["imageDigest"] = "sha256:" + digest("old image")
                elif change == "expired":
                    report["startedAt"] = "2026-11-20T11:59:59Z"
                elif change == "future":
                    report["finishedAt"] = "2026-11-20T15:00:01Z"
                elif change == "fixture":
                    report["mode"] = "fixture"
                else:
                    report["source"]["repository"] = "yaoguang-web"
                self.assertEqual(evaluate({"TEST-003": report}, CONTEXT)["TEST-003"]["status"], "BLOCKED")

    def test_case_coverage_and_observed_counters_are_both_required(self):
        report = record("TEST-001")
        report["cases"].pop()
        self.assertEqual(evaluate({"TEST-001": report}, CONTEXT)["TEST-001"]["status"], "UNEXECUTED")
        report = record("TEST-001")
        refused = next(case for case in report["cases"] if case["name"] == "wrong-method")
        refused["facts"]["handlerHits"] = 1
        self.assertEqual(evaluate({"TEST-001": report}, CONTEXT)["TEST-001"]["status"], "FAIL")

    def test_gamma_requires_every_protocol_phase_and_mode_with_real_node_ack_and_counters(self):
        report = record("TEST-013")
        report["windows"] = gamma_windows()
        passed = evaluate({"TEST-013": report}, CONTEXT)["TEST-013"]
        self.assertEqual(passed["status"], "PASS", passed)
        self.assertEqual(len(passed["gammaIntervals"]), 18)
        for issue in ("missing", "old-ack", "count", "connection", "duplicate", "stale-pod"):
            with self.subTest(issue=issue):
                changed = deepcopy(report)
                window = changed["windows"][1]
                if issue == "missing":
                    changed["windows"].pop()
                elif issue == "old-ack":
                    window["nodeAcks"]["node-a"] = window["generation"] - 1
                elif issue == "count":
                    window["envoyAttempts"] = 10001
                elif issue == "connection":
                    window["connections"] = 2 if window["mode"] == "single" else 1
                elif issue == "duplicate":
                    window["logicalCalls"] = 9999
                elif issue == "stale-pod":
                    window["pods"][0]["node"] = "old-node"
                self.assertNotEqual(evaluate({"TEST-013": changed}, CONTEXT)["TEST-013"]["status"], "PASS")

    def test_wireguard_requires_all_paths_and_cross_node_wire_counters(self):
        report = record("TEST-015")
        result = evaluate({"TEST-015": report}, CONTEXT)["TEST-015"]
        self.assertEqual(result["status"], "PASS", result)
        case = next(case for case in report["cases"] if case["name"] == "cross-northbound")
        case["facts"]["plainMarkers"] = 1
        self.assertEqual(evaluate({"TEST-015": report}, CONTEXT)["TEST-015"]["status"], "FAIL")

    def test_id_uniqueness_and_reuse_watermark_come_from_full_synthetic_samples(self):
        report = record("TEST-016")
        report["issuers"] = issuer_samples()
        result = evaluate({"TEST-016": report}, CONTEXT)["TEST-016"]
        self.assertEqual(result["status"], "PASS", result)
        for problem in ("duplicate", "slot", "watermark", "authority", "missing"):
            with self.subTest(problem=problem):
                changed = deepcopy(report)
                second = changed["issuers"][1]
                if problem == "duplicate":
                    changed["issuers"].append({**second, "podUid": "b9e0d811-c3eb-4480-861e-01ed38e9d1ab"})
                elif problem == "slot":
                    second["slot"] = 100
                elif problem == "watermark":
                    second["priorUpperMillis"] = ISSUANCE_MS + 1
                elif problem == "authority":
                    second["authority"] = "unknown-redis"
                elif problem == "missing":
                    changed["issuers"].pop()
                self.assertNotEqual(evaluate({"TEST-016": changed}, CONTEXT)["TEST-016"]["status"], "PASS")

    def test_node_inventory_must_cover_multi_node_evidence(self):
        report = record("TEST-014")
        report["nodes"] = {"node-a": NODES["node-a"]}
        self.assertEqual(evaluate({"TEST-014": report}, CONTEXT)["TEST-014"]["status"], "BLOCKED")
        report = record("TEST-015")
        report["nodes"] = {"node-a": NODES["node-a"]}
        only_one = replace(CONTEXT, nodes=report["nodes"])
        self.assertEqual(evaluate({"TEST-015": report}, only_one)["TEST-015"]["status"], "BLOCKED")


    def test_full_synthetic_batch_produces_all_sixteen_results(self):
        reports = {test_id: record(test_id) for test_id in TEST_IDS}
        reports["TEST-013"]["windows"] = gamma_windows()
        reports["TEST-016"]["issuers"] = issuer_samples()
        results = evaluate(reports, CONTEXT)
        self.assertEqual({key: result["status"] for key, result in results.items()},
                         dict.fromkeys(TEST_IDS, "PASS"))
        reports["TEST-013"]["windows"][0]["protocol"] = ["invalid-type"]
        self.assertEqual(evaluate(reports, CONTEXT)["TEST-013"]["status"], "BLOCKED")

    def test_read_evidence_hashes_validated_bytes_and_rejects_duplicates(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp).resolve()
            encoded = json.dumps(record("TEST-001"))
            (directory / "TEST-001.json").write_text(encoded, encoding="utf-8")
            (directory / "TEST-002.json").write_text('{"schemaVersion":2,"schemaVersion":2}', encoding="utf-8")
            results, hashes, rejected = read_evidence(directory)
            self.assertEqual(results, {"TEST-001": record("TEST-001")})
            self.assertEqual(hashes, {"TEST-001": digest(encoded)})
            self.assertEqual(rejected["TEST-002"]["status"], "BLOCKED")
            (directory / "unexpected.json").write_text(encoded, encoding="utf-8")
            with self.assertRaises(EvidenceError):
                read_evidence(directory)

    def test_load_context_reuses_the_registered_phase_and_release_locks(self):
        fixture = test_staging_runner.StagingRunnerTest()
        fixture.setUpClass()
        self.addCleanup(fixture.doClassCleanups)
        fixture.setUp()
        args = fixture.root, fixture.artifacts, fixture.run.context, fixture.run.run_id, CUT, NOW
        fixture._write_journal([fixture._verified(fixture.run.phases["crds"])])
        with self.assertRaisesRegex(EvidenceError, "phase journal is incomplete"):
            load_context(*args)
        fixture._write_journal([fixture._verified(phase) for phase in fixture.run.phases.values()])
        context = load_context(*args)
        self.assertEqual(context.scope, fixture.scope)
        self.assertEqual(context.journal_sha256, sha256(fixture.journal.read_bytes()).hexdigest())
        self.assertEqual(len(context.workloads), 18)
        self.assertTrue(context.pools)
        self.assertTrue(set(REQUIRED_WORKLOADS["TEST-016"]) <= context.workloads.keys())

    def test_cli_blocks_the_unregistered_checkout(self):
        result = subprocess.run(
            [sys.executable, "-m", "scripts.checks.accept_release_evidence", "--context", "stellar-staging",
             "--run-id", str(uuid4()), "--not-before", "2020-01-01T00:00:00Z",
             "--evidence", "out/evidence/native-staging"],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=10, check=False,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("BLOCKED:"))


def record(test_id, status="PASS"):
    cases = []
    if status == "PASS":
        for name, (outcome, facts) in CASE_RULES[test_id].items():
            metric = {key: (rule.start if isinstance(rule, range) else rule) for key, rule in facts.items()}
            case = {"name": name, "outcome": outcome, "proofSha256": digest(name), "facts": metric}
            if name in UID_PATH_CASES.get(test_id, ()):
                case["placement"] = {
                    "sourceNode": "node-a", "destinationNode": "node-a" if name.startswith("same-") else "node-b",
                    "identitySha256": digest("fixed-valid-identity"),
                }
            cases.append(case)
    return {"schemaVersion": 2, "scope": deepcopy(SCOPE), "mode": "staging",
            "phaseJournalSha256": CONTEXT.journal_sha256, "testId": test_id, "result": status,
            "startedAt": "2026-11-20T12:00:00Z", "finishedAt": "2026-11-20T14:30:00Z",
            "source": {"repository": OWNERS[test_id], "revision": "a" * 40},
            "nodes": deepcopy(NODES), "workloads": {key: deepcopy(WORKLOADS[key]) for key in REQUIRED_WORKLOADS[test_id]},
            "cases": cases}


def gamma_windows():
    windows = []
    for protocol in ("grpc-unary", "internal-http", "north-http"):
        for generation, phase in enumerate(("stable-before", "weighted", "stable-after"), 1):
            for mode in ("single", "comparison"):
                weight = 500 if phase == "weighted" else 0
                windows.append({"protocol": protocol, "phase": phase, "mode": mode, "generation": generation,
                                "method": "Echo" if protocol == "grpc-unary" else "GET",
                                "attempted": 10000, "failed": 0, "overloaded": 0, "logicalCalls": 10000,
                                "envoyAttempts": 10000, "sdkRetries": 0,
                                "connections": 1 if mode == "single" else 2,
                                "routeUid": "cc8bbbc0-041d-412d-9e66-2e1ccadb011b",
                                "traceSha256": digest(protocol + phase + mode),
                                "nodeAcks": {node: generation for node in NODES},
                                "pods": [{"podUid": "cc8bbbc0-041d-412d-9e66-2e1ccadb021b",
                                          "node": "node-a", "version": "stable", "count": 10000 - weight},
                                         {"podUid": "cc8bbbc0-041d-412d-9e66-2e1ccadb031b",
                                          "node": "node-b", "version": "canary", "count": weight}]})
    return windows


def snowflake(timestamp, slot):
    return str(((timestamp - SNOWFLAKE_EPOCH) << 22) | (slot << 12))


def issuer_samples():
    return [
        {"pool": "shared-id", "authority": "redis-cluster-staging", "workload": ISSUERS[0],
         "podUid": "55a96c9a-cd5a-4720-82ba-9c9002187df9", "node": "node-a", "slot": 1,
         "phase": "overlap", "priorUpperMillis": 0, "ids": [snowflake(ISSUANCE_MS, 1)]},
        {"pool": "shared-id", "authority": "redis-cluster-staging", "workload": ISSUERS[1],
         "podUid": "1185087d-bf60-4b86-9229-727aed3c1982", "node": "node-b", "slot": 1,
         "phase": "recovered", "priorUpperMillis": ISSUANCE_MS,
         "ids": [snowflake(ISSUANCE_MS + 1, 1)]},
        {"pool": "shared-id", "authority": "redis-cluster-staging", "workload": ISSUERS[1],
         "podUid": "3d0e128f-5398-471a-8045-e7cc9bc08298", "node": "node-b", "slot": 2,
         "phase": "overlap", "priorUpperMillis": 0, "ids": [snowflake(ISSUANCE_MS, 2)]},
    ]
