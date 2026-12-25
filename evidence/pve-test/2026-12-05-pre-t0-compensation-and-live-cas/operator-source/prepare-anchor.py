"""Build a guarded read-only SQL input and bind its actual snapshot to the unchanged scope intent."""
import argparse
from datetime import timedelta
from pathlib import Path
import re
import sys
from uuid import UUID

HERE = Path(__file__).resolve().parent
CATALOG = HERE.parent
sys.path.insert(0, str(CATALOG))
import window

ACTORS = {"tianshu", "jianshen"}
GRANTS = {"tianshu-shoubing", "tianshu-jianshen", "jianshen-shoubing"}
UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?\+00:00")
IDENTITY = {"database": "tianquan_shoubing_test", "oid": "17153", "owner": "shoubing_owner",
            "login": "shoubing_migrate", "role": "shoubing_owner", "recovery": False, "read_only": "on",
            "statement_timeout": "15s", "lock_timeout": "2s"}


def sql_inputs(state):
    since = window.parse(state["T0"]).isoformat()
    window.check(UTC.fullmatch(since), "EXACT_AUDIT_LOWER_BOUND_REQUIRED")
    old = window.private(CATALOG / "native-owner" / "fix-oauth.select.sql").decode().strip()
    window.check(old.endswith("ROLLBACK;") and old.count("ROLLBACK;") == 1, "ORIGINAL_READ_ONLY_SQL_DRIFT")
    extra = window.private(HERE / "version-anchor.select.sql").decode()
    window.check(extra.count("__AUDIT_SINCE__") == 2, "AUDIT_SQL_SENTINEL_DRIFT")
    return (old.removesuffix("ROLLBACK;") + extra.replace("__AUDIT_SINCE__", since)).encode()


def exact_read(state, original, raw, operation, expiry, now):
    window.check(state["stage"] == 1 and len(raw) == 3
                 and [row["section"] for row in raw] == ["identity", "fix-oauth", "version-anchor"],
                 "EXACT_ANCHOR_READBACK_REQUIRED")
    identity, config, anchor = raw
    window.check(all(identity.get(k) == v for k, v in IDENTITY.items())
                 and anchor["capturedAt"] == identity["at"]
                 and window.parse(anchor["auditSince"]) == window.parse(state["T0"])
                 and timedelta(0) <= now - window.parse(identity["at"]) <= timedelta(minutes=5),
                 "FRESH_READ_ONLY_PRIMARY_ANCHOR_REQUIRED")
    values = config["records"]
    window.check(original["direction"] == "ADD" and original["databaseOid"] == "17153"
                 and original["tenantId"] == "119667689788309504" and operation != original["operationId"]
                 and str(UUID(operation)) == operation
                 and now < expiry <= window.parse(state["stopNewStageUtc"]),
                 "NEW_OPERATION_BOUND_TO_APPROVED_UNCHANGED_ADD_INTENT")
    window.check(set(values["actors"]) == set(anchor["actors"]) == set(original["actors"]) == ACTORS
                 and set(values["grants"]) == set(original["grants"]) == GRANTS
                 and values["grants"] == original["grants"], "EXACT_UNCHANGED_GRANT_PREFIX_REQUIRED")
    for name, actual in values["actors"].items():
        old = original["actors"][name]
        snap = anchor["actors"][name]
        window.check({k: v for k, v in actual.items() if k != "version"} ==
                     {k: v for k, v in old.items() if k != "version"}
                     and snap["rowId"] == actual["rowId"] and snap["version"] == actual["version"]
                     and type(snap["version"]) is int and snap["version"] >= old["version"]
                     and (snap["version"] - old["version"]) % 2 == 0
                     and snap["security"]["enabled"] is True and type(snap["tokenAuditCount"]) is int,
                     "ACTOR_SCOPE_CREDENTIAL_SOURCE_OR_VERSION_DRIFT")
    command = dict(original, operationId=operation, expiresAt=expiry.isoformat(),
                   actors=values["actors"], grants=values["grants"])
    command_bytes = window.canonical(command)
    approval = {k: anchor[k] for k in ("auditSince", "capturedAt", "actors")}
    approval["commandSha256"] = window.digest(command_bytes)
    return command_bytes, approval


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="mode", required=True)
    text = sub.add_parser("sql")
    text.add_argument("--out", type=Path, required=True)
    seal = sub.add_parser("seal")
    for arg in ("case", "raw", "original-command", "reconciliation"):
        seal.add_argument("--" + arg, type=Path, required=True)
    for arg in ("raw-sha256", "original-command-sha256", "reconciliation-sha256", "operation", "expires"):
        seal.add_argument("--" + arg, required=True)
    args = cli.parse_args()
    state = window.doc(window.WINDOW / "state.json")
    if args.mode == "sql":
        window.write(args.out, sql_inputs(state))
        return
    window.private_dir(args.case)
    window.check(not any(args.case.iterdir()), "FRESH_FIX_CASE_REQUIRED")
    for path, expected in ((args.raw, args.raw_sha256), (args.original_command, args.original_command_sha256),
                           (args.reconciliation, args.reconciliation_sha256)):
        window.check(window.HEX.fullmatch(expected) and window.digest(window.private(path)) == expected,
                     "APPROVED_PROTECTED_INPUT_DRIFT")
    original = window.doc(args.original_command)
    reconcile = window.doc(args.reconciliation)
    window.check(reconcile["status"] == "ROOT_APPROVED_PRIOR_ATTEMPT_PROVEN_UNCOMMITTED"
                 and reconcile["oldCommandSha256"] == args.original_command_sha256
                 and reconcile["oldOperationId"] == original["operationId"] and reconcile["windowT0"] == state["T0"]
                 and reconcile["noPreviousFixStepsCommitted"] is True
                 and reconcile["unchangedConfigurationAndSecurityBaselinesVerified"] is True
                 and reconcile["readOnlyAnchorSha256"] == args.raw_sha256
                 and window.parse(state["T0"]) <= window.parse(reconcile["atUtc"]) <= window.utc(),
                 "PRIOR_UNKNOWN_OPERATION_REQUIRES_EXACT_ROOT_RECONCILIATION")
    command, anchor = exact_read(state, original, window.doc(args.raw), args.operation,
                                 window.parse(args.expires), window.utc())
    window.write(args.case / "command.json", command)
    window.write(args.case / "version-anchor.json", anchor)
    window.write(args.case / "anchor-review.json", {"windowT0": state["T0"], "originalCommandSha256": args.original_command_sha256,
                                                   "priorUncommittedProofSha256": args.reconciliation_sha256,
                                                   "readOnlyPrimarySnapshotSha256": args.raw_sha256,
                                                   "commandSha256": window.digest(command),
                                                   "anchorSha256": window.digest(window.canonical(anchor))})
    print("LIVE_CAS_ANCHOR_LOCAL_READY")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, TypeError) as error:
        raise SystemExit(str(error) if re.fullmatch(r"[A-Z][A-Z0-9_]{3,95}", str(error)) else type(error).__name__) from None
