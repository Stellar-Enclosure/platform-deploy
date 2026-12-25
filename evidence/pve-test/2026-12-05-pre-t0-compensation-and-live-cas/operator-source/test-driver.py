from copy import deepcopy
from datetime import datetime, timedelta, timezone
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = spec_from_file_location(name, HERE / path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


anchor = load("anchor", "prepare-anchor.py")
driver = load("driver", "fix-owner-job.py")
DEADLINE = datetime(2026, 12, 4, 16, 30, tzinfo=timezone.utc)
BASE = datetime(2026, 12, 4, 13, 30, tzinfo=timezone.utc)
NOW = DEADLINE - timedelta(minutes=5)
OP = "40000000-0000-4000-8000-000000000023"
OLD_OP = "40000000-0000-4000-8000-000000000018"
S = {"stage": 1, "T0": BASE.isoformat(), "stopNewStageUtc": DEADLINE.isoformat()}
CONFIG = {
    "actors": {
        name: {"rowId": id_, "version": id_ * 2, "credentialVersion": 2, "clientId": name + "-client",
               "sourceId": name + "-source", "sourceVersion": 7, "oldScopes": ["x"],
               "sourceUri": "scope-fixture", "managerClientId": name + "-manager"}
        for name, id_ in (("tianshu", 11), ("jianshen", 12))
    },
    "grants": {name: {"rowId": index, "version": 4, "resourceVersion": 3, "oldScopes": ["x"]}
               for index, name in enumerate(sorted(anchor.GRANTS), 21)},
}
ORIGINAL = dict(CONFIG, direction="ADD", databaseOid="17153", tenantId="119667689788309504",
                operationId=OLD_OP, expiresAt=DEADLINE.isoformat())


def stub():
    config = deepcopy(CONFIG)
    rows = {}
    for name, row in config["actors"].items():
        row["version"] += 2
        rows[name] = dict(rowId=row["rowId"], version=row["version"], tokenAuditCount=14, clientName=name,
                          accessTtlSeconds=300, refreshTtlSeconds=0, managerRowId=123,
                          managerCredentialVersion=1, security={"enabled": True})
    return [dict(anchor.IDENTITY, section="identity", at=NOW.isoformat()),
            {"section": "fix-oauth", "records": config},
            {"section": "version-anchor", "auditSince": BASE.isoformat(), "capturedAt": NOW.isoformat(), "actors": rows}]


class Guards(unittest.TestCase):
    def verify(self, raw):
        return anchor.exact_read(S, ORIGINAL, raw, OP, DEADLINE, NOW)

    def test_canonical_sql_stages_only_one_rollback(self):
        sql = anchor.sql_inputs(S).decode()
        self.assertEqual(1, sql.count("ROLLBACK;"))
        self.assertNotIn("__AUDIT_SINCE__", sql)
        self.assertEqual(2, sql.count(BASE.isoformat()))
        self.assertEqual(2, sql.count("CLIENT_CREDENTIALS_TOKEN_ISSUED"))

    def test_anchor_exact_two_actor_versions(self):
        raw = stub()
        command, projected = self.verify(raw)
        self.assertEqual(driver.window.digest(command), projected["commandSha256"])
        self.assertEqual(raw[2]["actors"], projected["actors"])

    def test_credential_source_or_audience_grant_drift(self):
        for key, value in (("credentialVersion", 3), ("sourceVersion", 8), ("oldScopes", ["y"])):
            raw = stub()
            raw[1]["records"]["actors"]["tianshu"][key] = value
            with self.assertRaisesRegex(ValueError, "ACTOR_SCOPE_CREDENTIAL_SOURCE_OR_VERSION_DRIFT"):
                self.verify(raw)
        raw = stub()
        raw[1]["records"]["grants"]["tianshu-shoubing"]["version"] += 1
        with self.assertRaisesRegex(ValueError, "UNCHANGED_GRANT_PREFIX"):
            self.verify(raw)

    def test_mutating_or_stale_anchor_is_rejected(self):
        raw = stub()
        raw[0]["read_only"] = "off"
        with self.assertRaisesRegex(ValueError, "FRESH_READ_ONLY_PRIMARY_ANCHOR"):
            self.verify(raw)
        raw = stub()
        raw[0]["at"] = raw[2]["capturedAt"] = (NOW - timedelta(minutes=5, seconds=1)).isoformat()
        with self.assertRaisesRegex(ValueError, "FRESH_READ_ONLY_PRIMARY_ANCHOR"):
            self.verify(raw)

    def test_done_receipt_checked_against_actual_cas_and_anchor(self):
        args = SimpleNamespace(approved_plan_sha="a" * 64, anchor_sha256="c" * 64)
        row = {"operationId": OLD_OP, "commandSha256": args.approved_plan_sha, "anchorSha256": args.anchor_sha256,
               "step": "tianshu", "rowId": 11, "expectedVersion": 32, "rowVersion": 33, "observedRowVersion": 35,
               "attempts": 2, "actors": {"tianshu": {"version": 35}, "jianshen": {"version": 24}}}
        driver.verify_done(row, ORIGINAL, args, "tianshu")
        for field, invalid in (("anchorSha256", "x" * 64), ("rowVersion", 25), ("attempts", 5)):
            broken = dict(row, **{field: invalid})
            with self.assertRaisesRegex(ValueError, "NATIVE_COMMIT_RECEIPT_MISMATCH"):
                driver.verify_done(broken, ORIGINAL, args, "tianshu")


if __name__ == "__main__":
    unittest.main(verbosity=2)
