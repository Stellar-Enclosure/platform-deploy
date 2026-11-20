from datetime import datetime, timezone
from hashlib import sha256
import csv
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import test_acceptance_evidence as acceptance
from scripts.checks.check_cutover_gate import CutoverError, verify_cutover, verify_suite
from scripts.evidence.acceptance_contract import TEST_IDS
from scripts.evidence.scrub import publish


START = "2026-11-20T14:35:00Z"
FENCE = "2026-11-20T14:41:00Z"
RESTORE = "2026-11-20T14:45:00Z"
ISSUER_RESTORE = "2026-11-20T14:47:00Z"
HANDOFF = "2026-11-20T14:50:00Z"
END = "2026-11-20T14:59:00Z"
BROWSER_TIME = "2026-11-20T14:20:00Z"
BROWSER_IDS = (
    "PORTAL_SIGN_IN", "STANDALONE_SIGN_IN", "DIRECT_REST", "SSE_RESUME", "ACCESS_REAUTHORIZE",
    "WRONG_AUDIENCE", "WRONG_TENANT", "TENANT_SWITCH", "LOCAL_LOGOUT", "GLOBAL_LOGOUT",
    "BROWSER_CREDENTIAL_BOUNDARY",
)
CONTRACT_KINDS = ("http", "rpc", "browser", "mcp", "model", "callback", "run", "storage", "job", "config")
MAP_FIELDS = (
    "contract_id", "kind", "legacy_repo", "legacy_commit", "legacy_path", "legacy_sha256",
    "native_repo", "native_path", "native_contract", "exposure", "native_protocol",
    "owner", "authorization", "migration", "rollback", "test_id",
)


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return checksum(path)


def millisecond(value):
    return int(datetime.fromisoformat(value).astimezone(timezone.utc).timestamp() * 1000)


class CutoverGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.signing_directory = Path(temp.name).resolve()
        cls.trust = {}
        for role in ("network", "dba"):
            key = cls.signing_directory / f"{role}.key"
            public = cls.signing_directory / f"{role}.pem"
            cls.openssl("genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256", "-out", key)
            cls.openssl("pkey", "-in", key, "-pubout", "-out", public)
            cls.trust[role] = (public, checksum(public))

    @staticmethod
    def openssl(*command):
        subprocess.run(["openssl", *command], check=True, capture_output=True, timeout=10)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.bundle = self.root / "cutover"
        self.rows = [self.row(kind) for kind in CONTRACT_KINDS]
        self.contract_map = self.root / "contract-map.csv"
        self.acceptance_dir = self.root / "published"
        raw = self.root / "raw"
        raw.mkdir()
        reports = {test_id: acceptance.record(test_id) for test_id in TEST_IDS}
        reports["TEST-013"]["windows"] = acceptance.gamma_windows()
        reports["TEST-016"]["issuers"] = acceptance.issuer_samples()
        browser_digest = self.write_browser()
        for case in reports["TEST-012"]["cases"]:
            case["proofSha256"] = browser_digest
        for test_id, report in reports.items():
            write_json(raw / f"{test_id}.json", report)
        publish(raw, self.acceptance_dir)
        self.document = {
            "schemaVersion": 1, "scope": acceptance.SCOPE, "mode": "staging",
            "phaseJournalSha256": acceptance.CONTEXT.journal_sha256,
            "startedAt": START, "finishedAt": END,
            "acceptanceSha256": {t: checksum(self.acceptance_dir / f"{t}.json") for t in TEST_IDS},
            "contractMapSha256": self.write_map(),
            "proofs": {
                "isolation": self.proof("isolation", START, {
                    "syntheticOnly": True, "productionDnsWrites": 0, "productionTraffic": 0}),
                "legacy-inventory": self.proof("legacy-inventory", START, {
                    "contractIds": [row["contract_id"] for row in self.rows],
                    "unmappedUrls": 0, "unmappedJobs": 0, "unmappedStorage": 0,
                    "unresolvedMcpConflicts": 0, "unmappedProtocols": 0}),
                "drain": self.proof("drain", START, {
                    "inFlightWrites": 0, "unrecoverableRuns": 0, "unsettledQuota": 0,
                    "unreconciledCallbacks": 0, "uncheckpointedTasks": 0}),
                "legacy-fenced": self.proof("legacy-fenced", FENCE, {
                    "oldWriters": 0, "oldConsumers": 0, "oldPublishers": 0, "oldSchedulers": 0,
                    "oldCredentialsActive": 0, "oldIngressAccepts": 0}),
                "restore": self.proof("restore", RESTORE, {
                    "rowCountMismatches": 0, "digestMismatches": 0, "brokenReferences": 0,
                    "lostTombstones": 0, "ambiguousIdempotencyRecords": 0, "lostSettlements": 0,
                    "replayedCompletedJobs": 0, "checkpointRestored": True, "fallbackRestored": True}),
                "protection": self.proof("protection", HANDOFF, {
                    "gatewayClass": "cilium", "qualifiedNodes": acceptance.NODES,
                    "productionGuardQualified": True, "failedFirewallProbes": 0, "plaintextFallbacks": 0}),
                "sole-handoff": self.proof("sole-handoff", HANDOFF, {
                    "nativeVipOwners": 1, "nativeWriters": 1, "nativeConsumers": 1,
                    "oldIngressAccepts": 0, "externalProbePassed": True, "internalProbePassed": True,
                    "productionTrafficMirrors": 0}),
            },
            "browserIndexSha256": browser_digest,
            "browserIntentSha256": checksum(self.bundle / "browser/intent.json"),
            "fallbackSha256": self.write_fallback(),
            "idRecoverySha256": self.write_issuance(),
        }
        self.sign()

    @staticmethod
    def row(kind):
        return {
            "contract_id": f"legacy-{kind}", "kind": kind, "legacy_repo": "fixture-legacy",
            "legacy_commit": "a" * 40, "legacy_path": f"src/{kind}.json",
            "legacy_sha256": acceptance.digest(kind), "native_repo": "fixture-native",
            "native_path": f"src/{kind}.json", "native_contract": f"contract-{kind}",
            "exposure": "internal", "native_protocol": "h2c" if kind == "rpc" else "https-json",
            "owner": "fixture-owner", "authorization": "resource-policy", "migration": "checked-import",
            "rollback": "previous-native-set", "test_id": "TEST-009",
        }

    def write_map(self):
        with self.contract_map.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, MAP_FIELDS)
            writer.writeheader()
            writer.writerows(self.rows)
        return checksum(self.contract_map)

    def proof(self, name, timestamp, facts):
        return write_json(self.bundle / "proofs" / f"{name}.json", {
            "schemaVersion": 1, "scope": acceptance.SCOPE, "name": name, "observedAt": timestamp, "facts": facts,
        })

    def write_browser(self):
        browser = self.bundle / "browser"
        manifest = {"schemaVersion": 1, "runId": acceptance.SCOPE["runId"]}
        digest = write_json(browser / "manifest.json", manifest)
        common = {"schemaVersion": 1, "scope": "DIRECT_CILIUM_BROWSER", "status": "PASSED",
                  "runId": manifest["runId"], "manifestSha256": digest, "observedAt": BROWSER_TIME}
        write_json(browser / "intent.json", {"runId": manifest["runId"], "manifestSha256": digest,
                                              "caseSet": "full", "startedAt": "2026-11-20T14:00:00Z"})
        cases = []
        for case_id in BROWSER_IDS:
            filename = f"browser-cilium-{case_id.lower().replace('_', '-')}.json"
            checksum = write_json(browser / filename, {**common, "caseId": case_id})
            cases.append({"caseId": case_id, "path": filename, "sha256": checksum})
        return write_json(browser / "browser-cilium-direct.json", {**common, "cases": cases})

    def write_fallback(self):
        fallback = self.bundle / "fallback"
        assets = {}
        for name, filename in (
            ("images", "images.oci.tar"), ("routes", "routes.yaml"), ("policies", "policies.yaml"),
            ("config", "config.json"), ("dataCheckpoint", "checkpoint.json"),
        ):
            asset = fallback / filename
            asset.parent.mkdir(parents=True, exist_ok=True)
            asset.write_text(f"synthetic {name}\n", encoding="utf-8")
            assets[name] = {"path": filename, "sha256": checksum(asset)}
        return write_json(fallback / "manifest.json", {
            "schemaVersion": 1, "strategy": "cilium-native", "gatewayClass": "cilium",
            "releaseSetSha256": acceptance.digest("restorable native release"), "assets": assets,
            "idAuthorities": {"shared-id": "redis-cluster-staging"},
        })

    def write_issuance(self, **overrides):
        return write_json(self.bundle / "issuer-recovery.json", {
            "schemaVersion": 1, "scope": acceptance.SCOPE, "observedAt": ISSUER_RESTORE,
            "pools": {"shared-id": {
                "authority": "redis-cluster-staging", "authorityGeneration": 2,
                "oldStaticIssuers": 0, "oldWorkers": 0, "redisClusterVerified": True, "isolatedSynthetic": True,
                "historicalUpperMillis": millisecond(FENCE) - 5000, "restoredUpperMillis": millisecond(FENCE),
                "firstNewIdMillis": millisecond(ISSUER_RESTORE), **overrides,
            }},
        })

    def sign(self):
        path = self.bundle / "rehearsal.json"
        write_json(path, self.document)
        for role in ("network", "dba"):
            self.openssl("dgst", "-sha256", "-sign", self.signing_directory / f"{role}.key",
                         "-out", self.bundle / f"{role}.sig", path)

    def verify(self, trust=None):
        return verify_cutover(acceptance.CONTEXT, self.acceptance_dir, self.contract_map,
                              self.bundle, self.trust if trust is None else trust)

    def test_rehearsal_validates_both_signatures_and_only_returns_staging_result(self):
        result = self.verify()
        self.assertEqual(result["result"], "REHEARSED")
        self.assertEqual(result["scope"], acceptance.SCOPE)
        self.assertEqual(result["fallbackReleaseSetSha256"], acceptance.digest("restorable native release"))
        self.assertEqual(result["rehearsalSha256"], checksum(self.bundle / "rehearsal.json"))

    def test_rejected_or_replaced_acceptance_evidence_never_rehearses(self):
        report = self.acceptance_dir / "TEST-016.json"
        fixture = json.loads(report.read_bytes())
        self.document["acceptanceSha256"]["TEST-016"] = write_json(report, {**fixture, "mode": "fixture"})
        self.sign()
        with self.assertRaisesRegex(CutoverError, "acceptance"):
            self.verify()

    def test_rejects_new_writes_or_replay_before_recovery(self):
        for name, when, count in (("legacy-fenced", FENCE, 1), ("sole-handoff", START, 0)):
            with self.subTest(name=name):
                proof = json.loads((self.bundle / "proofs" / f"{name}.json").read_bytes())
                if count:
                    proof["facts"]["oldWriters"] = count
                self.document["proofs"][name] = self.proof(name, when, proof["facts"])
                self.sign()
                with self.assertRaises(CutoverError):
                    self.verify()

    def test_rejects_original_port_without_native_northbound_grpc_replacement(self):
        row = next(row for row in self.rows if row["kind"] == "rpc")
        row["exposure"] = "north"
        self.document["contractMapSha256"] = self.write_map()
        self.sign()
        with self.assertRaisesRegex(CutoverError, "northbound"):
            self.verify()

    def test_rejects_fenced_but_regressed_watermark_and_wrong_authority(self):
        for invalid in ({"firstNewIdMillis": millisecond(FENCE)},
                        {"restoredUpperMillis": 1}, {"authority": "another-redis"}, {"oldWorkers": 1}):
            with self.subTest(invalid=invalid):
                self.document["idRecoverySha256"] = self.write_issuance(**invalid)
                self.sign()
                with self.assertRaises(CutoverError):
                    self.verify()

    def test_rejects_missing_fallback_and_tampered_browser_case(self):
        checkpoint = self.bundle / "fallback/checkpoint.json"
        original = checkpoint.read_bytes()
        checkpoint.unlink()
        with self.assertRaisesRegex(CutoverError, "fallback"):
            self.verify()
        checkpoint.write_bytes(original)
        case = self.bundle / "browser/browser-cilium-local-logout.json"
        case.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(CutoverError, "browser"):
            self.verify()

    def test_rejects_one_signer_for_two_roles_and_old_signed_times(self):
        with self.assertRaisesRegex(CutoverError, "distinct"):
            self.verify(trust=dict.fromkeys(("network", "dba"), self.trust["network"]))
        self.document["finishedAt"] = "2026-11-21T12:00:00Z"
        self.sign()
        with self.assertRaisesRegex(CutoverError, "time"):
            self.verify()

    def test_browser_rejects_unbound_acceptance_and_partial_intent(self):
        intent = self.bundle / "browser/intent.json"
        old = intent.read_bytes()
        self.document["browserIntentSha256"] = write_json(intent, {**json.loads(old), "caseSet": "partial"})
        self.sign()
        with self.assertRaisesRegex(CutoverError, "browser"):
            self.verify()
        intent.write_bytes(old)
        self.document["browserIntentSha256"] = checksum(intent)
        test_path = self.acceptance_dir / "TEST-012.json"
        report = json.loads(test_path.read_bytes())
        report["cases"][0]["proofSha256"] = "a" * 64
        self.document["acceptanceSha256"]["TEST-012"] = write_json(test_path, report)
        self.sign()
        with self.assertRaisesRegex(CutoverError, "browser"):
            self.verify()

    def test_wireguard_suite_requires_its_discriminating_evidence(self):
        verified = verify_suite(acceptance.CONTEXT, self.acceptance_dir, "wireguard")
        self.assertEqual(verified["result"], "VERIFIED_SUITE")
        self.assertEqual(verified["acceptanceSha256"],
                         {"TEST-015": self.document["acceptanceSha256"]["TEST-015"]})
        report = self.acceptance_dir / "TEST-015.json"
        value = json.loads(report.read_bytes())
        case = next(case for case in value["cases"] if case["name"] == "cross-gamma")
        case["facts"]["plainMarkers"] = 1
        write_json(report, value)
        with self.assertRaisesRegex(CutoverError, "TEST-015"):
            verify_suite(acceptance.CONTEXT, self.acceptance_dir, "wireguard")

    def test_rejects_signature_from_a_different_manifest(self):
        self.document["finishedAt"] = "2026-11-20T14:55:00Z"
        write_json(self.bundle / "rehearsal.json", self.document)
        with self.assertRaisesRegex(CutoverError, "signature"):
            self.verify()
