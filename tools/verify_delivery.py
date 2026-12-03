#!/usr/bin/env python3
"""Replay tenant ingress Phase 3 or Phase 4A delivery checks offline."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


WORKSPACE = Path(__file__).resolve().parents[2]
EVIDENCE = Path("platform-deploy/evidence/pve-test")
PHASE_PREFIX = "2026-12-02-tenant-ingress-"
PHASE2 = Path("evidence/pve-test") / f"{PHASE_PREFIX}phase2"
FRONTENDS = ("portal", "tianquan-jianshen-web", "yuheng-web", "tianshu-web")
UNTRACKED_MODES = {"phase3": "all", "phase4a": "normal"}
FROZEN_SPEC = Path("docs/egon/spec/2026-12-02-tenant-ingress-phase0")
STARTER_PATH = Path(
    "top/egon/stellar-enclosure-tianquan-shoubing-starter/0.0.1/"
    "stellar-enclosure-tianquan-shoubing-starter-0.0.1.jar"
)
ORIGINAL_STARTER_SHA256 = "043f57f2a1a608230dedc327c692d4d2653a0075ff4a9969b13413adf6c391b4"


class VerificationError(Exception):
    """The current inputs differ from the recorded baseline."""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", str(repo), *args],
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"},
    )


def validate_preservation(workspace, phase, baseline, starter=None):
    """Check the current worktree and artifacts against the selected delivery baseline."""
    protected = baseline["protectedFiles"]
    mismatches = [
        name
        for name, expected in protected.items()
        if not (workspace / name).is_file() or digest(workspace / name) != expected
    ]
    if mismatches:
        raise VerificationError("protected files changed: " + ", ".join(mismatches))

    frontends = []
    for repo in FRONTENDS:
        root = workspace / repo
        head = git(root, "rev-parse", "HEAD").decode().strip()
        status = git(
            root, "status", "--porcelain=v1", f"--untracked-files={UNTRACKED_MODES[phase]}"
        ).decode().strip()
        if head != baseline["repositories"][repo]["head"]:
            raise VerificationError(f"{repo}: HEAD changed")
        if status != baseline["repositories"][repo]["status"].strip():
            raise VerificationError(f"{repo}: worktree status changed")
        record_path = (
            workspace / EVIDENCE / f"{PHASE_PREFIX}phase1" / "artifacts" / repo / "artifact-record.json"
        )
        artifact_files = json.loads(record_path.read_text())["artifactFiles"]
        for item in artifact_files:
            path = root / ".generated/tenant-ingress-phase1/dist" / item["path"]
            if not path.is_file() or digest(path) != item["sha256"]:
                raise VerificationError(f"{repo}: Phase 1 dist changed: {item['path']}")
        frontends.append({
            "repository": repo,
            "head": head,
            "headUnchanged": True,
            "sourceStatusUnchanged": True,
            "phase1DistFiles": len(artifact_files),
        })

    result = {
        "result": "PASS",
        "checkedAtUtc": datetime.now(timezone.utc).isoformat(),
        "protectedFileCount": len(protected),
        "changedProtectedFiles": [],
        "frontendWorkRemainsUncommitted": True,
        "frontends": frontends,
    }
    if phase == "phase4a":
        platform = workspace / "platform-deploy"
        head = baseline["repositories"]["platform-deploy"]["head"]
        frozen = []
        for name in ("tenant-ingress.schema.json", "httproute.template.yaml"):
            relative = FROZEN_SPEC / name
            original = git(platform, "show", f"{head}:{relative}")
            current_sha256 = digest(platform / relative)
            if hashlib.sha256(original).hexdigest() != current_sha256:
                raise VerificationError(f"{name}: frozen contract changed")
            frozen.append({"path": relative.as_posix(), "sha256": current_sha256})
        if starter is None:
            repository = Path(os.environ.get("PHASE3_MAVEN_REPO", Path.home() / "maven/repository"))
            starter = repository / STARTER_PATH
        if not starter.is_file() or digest(starter) != ORIGINAL_STARTER_SHA256:
            raise VerificationError("original Phase 3 Maven Starter missing or overwritten")
        result.update(frozenArtifacts=frozen, originalStarterSha256=ORIGINAL_STARTER_SHA256)
    return result


def redirect_output(source, original, replacement):
    if source.count(original) != 1:
        raise VerificationError("expected one receipt path in the Phase 2 verifier source")
    return source.replace(original, replacement)


def run_contract_checks(workspace, baseline_head, output, frozen=False):
    """Write only the two contract receipts to the selected output directory."""
    platform = workspace / "platform-deploy"
    schema_path = PHASE2 / "verify-contract.cjs"
    route_path = PHASE2 / "verify-routes.py"
    if frozen:
        schema_source = git(platform, "show", f"{baseline_head}:{schema_path}")
        javascript = redirect_output(
            schema_source.decode(),
            "path.join(__dirname,'schema-validation.json')",
            json.dumps(str(output / "schema-validation.json")),
        )
        subprocess.run(["node", "-e", javascript], cwd=workspace, check=True)
    else:
        schema_tool = platform / "tools/verify_contract.mjs"
        schema_source = schema_tool.read_bytes()
        args = ["--workspace", str(workspace), "--output", str(output / "schema-validation.json")]
        subprocess.run(["node", str(schema_tool), *args], cwd=workspace, check=True)

    cache = os.environ.get("UV_CACHE_DIR", "/tmp/stellar-phase0-uv-cache")
    python = [
        "uv", "run", "--no-project", "--cache-dir", cache, "--offline",
        "--with", "jsonschema==4.26.0", "--with", "pyyaml==6.0.4", "python",
    ]
    if frozen:
        # The original verifier predates --output and derives input paths from __file__.
        route_source = git(platform, "show", f"{baseline_head}:{route_path}")
        source = redirect_output(
            route_source.decode(),
            "(evidence / 'route-validation.json')",
            f"Path({str(output / 'route-validation.json')!r})",
        )
        with tempfile.TemporaryDirectory(prefix="tenant-ingress-offline-") as scratch:
            runner = Path(scratch) / "routes.py"
            runner.write_text(f"__file__ = {str(platform / route_path)!r}\n{source}")
            subprocess.run([*python, str(runner)], cwd=workspace, check=True)
    else:
        route_tool = platform / "tools/verify_routes.py"
        route_source = route_tool.read_bytes()
        args = ["--workspace", str(workspace), "--output", str(output / "route-validation.json")]
        subprocess.run([*python, str(route_tool), *args], cwd=workspace, check=True)
    print(
        "Input source SHA-256:",
        hashlib.sha256(schema_source).hexdigest(),
        hashlib.sha256(route_source).hexdigest(),
    )


def main(argv=None, *, default_phase=None, default_output=None, frozen_default=False):
    parser = argparse.ArgumentParser(description=__doc__)
    if default_phase is None:
        parser.add_argument("--phase", choices=UNTRACKED_MODES, required=True, help="delivery baseline to use")
    else:
        parser.set_defaults(phase=default_phase)
    parser.add_argument(
        "--check", choices=("all", "preservation", "contracts"), default="all",
        help="checks to run (default: all)",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=default_output,
        help="receipt directory (default: "
        + ("the historical evidence directory" if default_output else "a new temporary directory") + ")",
    )
    parser.add_argument(
        "--frozen-contracts", action="store_true", default=frozen_default,
        help="read the original Phase 2 verifier sources from the recorded local Git revision",
    )
    args = parser.parse_args(argv)
    evidence = WORKSPACE / EVIDENCE / f"{PHASE_PREFIX}{args.phase}"
    try:
        baseline = json.loads((evidence / "baseline.json").read_text())
        preservation = None
        if args.check in ("all", "preservation"):
            preservation = validate_preservation(WORKSPACE, args.phase, baseline)
        output = args.output_dir
        if output is None:
            output = Path(tempfile.mkdtemp(prefix=f"tenant-ingress-{args.phase}-"))
        output = output.resolve()
        output.mkdir(parents=True, exist_ok=True)
        if preservation is not None:
            (output / "preservation.json").write_text(json.dumps(preservation, indent=2, ensure_ascii=False) + "\n")
        if args.check in ("all", "contracts"):
            head = baseline["repositories"]["platform-deploy"]["head"]
            run_contract_checks(WORKSPACE, head, output, args.frozen_contracts)
    except (OSError, subprocess.CalledProcessError, VerificationError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"PASS: {args.phase} {args.check}; receipts: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
