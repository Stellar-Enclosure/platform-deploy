"""Verify scrubbed native acceptance evidence against a completed staging phase journal."""

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path

from scripts.checks.staging_runner import _report, prepare_run, verified_phases
from scripts.checks.workload_release_set import _read_object, load_release_inputs
from scripts.evidence.acceptance_contract import (
    ContractError, FailedObservation, IncompleteEvidence, OWNERS, REQUIRED_WORKLOADS,
    TEST_IDS, parse_utc, verify_cases, verify_gamma, verify_issuers,
)
from scripts.evidence.scrub import EvidenceError, read_checked_with_digest, sanitize


@dataclass(frozen=True)
class AcceptanceContext:
    scope: dict
    journal_sha256: str
    nodes: dict
    workloads: dict
    pools: dict
    not_before: datetime
    now: datetime


def _outcome(status, reason):
    return {"status": status, "reason": reason}


def _scope_matches(report, test_id, context):
    return (
        report["schemaVersion"] == 2
        and report["testId"] == test_id
        and report["mode"] == "staging"
        and report["scope"] == context.scope
        and report["phaseJournalSha256"] == context.journal_sha256
        and report["source"]["repository"] == OWNERS[test_id]
        and context.not_before <= parse_utc(report["startedAt"])
        and parse_utc(report["finishedAt"]) <= context.now
        and report["nodes"] == context.nodes
        and all(context.workloads.get(key) == artifact for key, artifact in report["workloads"].items())
    )


def _evaluate_report(report, test_id, context):
    try:
        sanitized = sanitize(report)
    except EvidenceError as exc:
        return _outcome("BLOCKED", str(exc))
    if not _scope_matches(sanitized, test_id, context):
        return _outcome("BLOCKED", "report scope, time, owner, nodes, or release artifacts differ")
    if len(context.nodes) < 2 and test_id in ("TEST-013", "TEST-014", "TEST-015", "TEST-016"):
        return _outcome("BLOCKED", "registered acceptance topology requires at least two nodes")
    if report["result"] != "PASS":
        return _outcome(report["result"], "owning repository reported this result")
    if not set(REQUIRED_WORKLOADS[test_id]).issubset(report["workloads"]):
        return _outcome("UNEXECUTED", "required workload observations are missing")

    details = {}
    try:
        verify_cases(report)
        if test_id == "TEST-013":
            details["gammaIntervals"] = verify_gamma(report.get("windows", ()), context.nodes)
        if test_id == "TEST-016":
            verify_issuers(report.get("issuers", ()), report, context.pools)
    except IncompleteEvidence as exc:
        return _outcome("UNEXECUTED", str(exc))
    except FailedObservation as exc:
        return _outcome("FAIL", str(exc))
    return {**_outcome("PASS", "required observations satisfied"), **details}


def evaluate(reports, context):
    """Evaluate all test IDs independently so missing and failed tests remain visible."""
    return {
        test_id: (_evaluate_report(reports[test_id], test_id, context) if test_id in reports
                  else _outcome("UNEXECUTED", "report is missing"))
        for test_id in TEST_IDS
    }


def load_context(root, artifacts, kube_context, run_id, not_before, now):
    if not_before > now:
        raise EvidenceError("acceptance start is in the future")
    root = Path(root).resolve()
    staging = root / "environments/staging"
    lock = staging / "release-set.lock.json"
    _, release_digest = _read_object(lock)
    run = prepare_run(root, artifacts, kube_context, run_id)
    journal = run.directory() / "journal.json"
    _, journal_digest = _report(journal)
    if verified_phases(run) != tuple(run.phases):
        raise EvidenceError("staging phase journal is incomplete")
    release = load_release_inputs(staging)
    if _read_object(lock)[1] != release_digest or _report(journal)[1] != journal_digest:
        raise EvidenceError("staging inputs changed during acceptance preparation")
    workloads = {
        f'{row["namespace"]}/{row["name"]}':
            {"imageDigest": row["image"].rsplit("@", 1)[1], "sourceCommit": row["sourceCommit"]}
        for row in release["workloads"]
    }
    pools = {pool["name"]: pool for pool in release["idPools"]}
    return AcceptanceContext(run.scope(), journal_digest, dict(release["cluster"].nodes),
                             workloads, pools, not_before, now)


def read_evidence(directory):
    """Read one published report per test and retain hashes of the checked bytes."""
    directory = Path(directory).absolute()
    if directory.resolve() != directory:
        raise EvidenceError("acceptance directory cannot use symlinks or parent traversal")
    if not directory.exists():
        return {}, {}, {}
    if not directory.is_dir():
        raise EvidenceError("expected a published acceptance directory")
    reports, digests, rejected = {}, {}, {}
    for path in sorted(directory.iterdir()):
        test_id = path.stem
        if test_id not in TEST_IDS or path.suffix != ".json":
            raise EvidenceError("unexpected file in published acceptance directory")
        try:
            reports[test_id], digests[test_id] = read_checked_with_digest(path)
        except (EvidenceError, OSError):
            rejected[test_id] = _outcome("BLOCKED", "published evidence failed shape or safety checks")
    return reports, digests, rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--not-before", required=True, help="approved acceptance start in ISO 8601 UTC")
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--artifact-dir", type=Path, default=Path(".private/artifacts"))
    args = parser.parse_args()
    try:
        now = datetime.now(timezone.utc)
        context = load_context(Path.cwd(), args.artifact_dir, args.context, args.run_id, parse_utc(args.not_before), now)
        reports, digests, rejected = read_evidence(args.evidence)
        results = evaluate(reports, context)
        results.update(rejected)
        for test_id, digest in digests.items():
            results[test_id]["evidenceSha256"] = digest
        passed = all(result["status"] == "PASS" for result in results.values())
        print(json.dumps({"schemaVersion": 1, "scope": context.scope, "phaseJournalSha256": context.journal_sha256,
                          "notBefore": args.not_before, "result": "PASS" if passed else "BLOCKED",
                          "tests": results}, indent=2, sort_keys=True))
        return 0 if passed else 1
    except (EvidenceError, ContractError) as exc:
        parser.exit(1, f"BLOCKED: {exc}\n")
    except (OSError, ValueError, TypeError, KeyError, IndexError):
        parser.exit(1, "BLOCKED: registered staging input, journal, or evidence is invalid or unavailable\n")


if __name__ == "__main__":
    raise SystemExit(main())
