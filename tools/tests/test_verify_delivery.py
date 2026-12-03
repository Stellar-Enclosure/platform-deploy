import contextlib
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_delivery


class VerifyDeliveryTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.workspace = Path(scratch.name)
        self.baseline = {
            "protectedFiles": {"old.txt": self.write("old.txt", b"protected")},
            "repositories": {"platform-deploy": {"head": "frozen-head"}},
        }
        self.frozen = {
            verify_delivery.FROZEN_SPEC / name: name.encode()
            for name in ("tenant-ingress.schema.json", "httproute.template.yaml")
        }
        for path, content in self.frozen.items():
            self.write(Path("platform-deploy") / path, content)
        for repo in verify_delivery.FRONTENDS:
            self.baseline["repositories"][repo] = {"head": "frontend-head", "status": "?? new"}
            file_digest = self.write(f"{repo}/.generated/tenant-ingress-phase1/dist/asset.js", b"bundle")
            record = verify_delivery.EVIDENCE / f"{verify_delivery.PHASE_PREFIX}phase1"
            record = record / "artifacts" / repo / "artifact-record.json"
            self.write(record, json.dumps({"artifactFiles": [{"path": "asset.js", "sha256": file_digest}]}).encode())

    def write(self, relative, content):
        path = self.workspace / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return hashlib.sha256(content).hexdigest()

    def local_git(self, repo, *args):
        if args == ("rev-parse", "HEAD"):
            return b"frontend-head\n"
        if args[0] == "status":
            return b"?? new\n"
        if args[0] == "show":
            head, _, relative = args[1].partition(":")
            self.assertEqual("frozen-head", head)
            return self.frozen[Path(relative)]
        self.fail(f"Unexpected Git input from {repo}: {args}")

    def test_phase3_checks_all_untracked_entries_and_original_dist(self):
        with patch.object(verify_delivery, "git", side_effect=self.local_git) as git:
            result = verify_delivery.validate_preservation(self.workspace, "phase3", self.baseline)
            statuses = [args[-1] for args, _ in git.call_args_list if args[1] == "status"]
        self.assertEqual(["--untracked-files=all"] * 4, statuses)
        self.assertEqual([1, 1, 1, 1], [row["phase1DistFiles"] for row in result["frontends"]])
        self.assertNotIn("frozenArtifacts", result)

    def test_phase4a_checks_frozen_fixtures_and_starter(self):
        starter_hash = self.write("starter.jar", b"starter")
        starter = self.workspace / "starter.jar"
        with patch.object(verify_delivery, "git", side_effect=self.local_git) as git:
            with patch.object(verify_delivery, "ORIGINAL_STARTER_SHA256", starter_hash):
                result = verify_delivery.validate_preservation(self.workspace, "phase4a", self.baseline, starter)
                self.write("starter.jar", b"overwritten")
                with self.assertRaisesRegex(verify_delivery.VerificationError, "Starter missing or overwritten"):
                    verify_delivery.validate_preservation(self.workspace, "phase4a", self.baseline, starter)
            statuses = [args[-1] for args, _ in git.call_args_list if args[1] == "status"]
        self.assertEqual(["--untracked-files=normal"] * 8, statuses)
        self.assertEqual([path.as_posix() for path in self.frozen], [row["path"] for row in result["frozenArtifacts"]])
        self.assertEqual(starter_hash, result["originalStarterSha256"])

    def test_changed_protected_file_fails_before_any_receipt_write_or_git_call(self):
        phase = "phase4a"
        evidence = verify_delivery.EVIDENCE / f"{verify_delivery.PHASE_PREFIX}{phase}"
        self.write(evidence / "baseline.json", json.dumps(self.baseline).encode())
        self.write("old.txt", b"changed")
        output = self.workspace / "receipts"
        stderr = io.StringIO()
        with patch.object(verify_delivery, "WORKSPACE", self.workspace):
            with patch.object(verify_delivery, "git") as git:
                with contextlib.redirect_stderr(stderr):
                    result = verify_delivery.main(["--phase", phase, "--output-dir", str(output)])
                git.assert_not_called()
        self.assertEqual(1, result)
        self.assertIn("protected files changed: old.txt", stderr.getvalue())
        self.assertFalse(output.exists())

    def test_historical_wrappers_offer_help_outside_checkout(self):
        for phase in ("phase3", "phase4a"):
            folder = verify_delivery.EVIDENCE / f"{verify_delivery.PHASE_PREFIX}{phase}"
            entrypoint = verify_delivery.WORKSPACE / folder / "verify-delivery.py"
            with self.subTest(phase=phase):
                result = subprocess.run(
                    [sys.executable, "-B", str(entrypoint), "--help"],
                    cwd=self.workspace, text=True, capture_output=True, check=True,
                )
                self.assertIn("--check", result.stdout)
                self.assertIn("--output-dir", result.stdout)
                self.assertIn("the historical evidence directory", " ".join(result.stdout.split()))


if __name__ == "__main__":
    unittest.main()
