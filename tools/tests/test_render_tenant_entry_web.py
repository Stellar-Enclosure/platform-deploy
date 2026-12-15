"""Exercise the standalone entry-web profile and its historical entry point."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

if __package__:
    from ._ingress_baseline import ingress_checkout
else:
    from _ingress_baseline import ingress_checkout

REGISTRY = "harbor.k8s.internal.egon.top/stellar-enclosure/"


class StaticCandidateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = ingress_checkout(cls)
        cls.profile = [str(cls.root / "tools/render_tenant_ingress.py"), "entry-web"]
        cls.wrapper = [str(cls.root / "candidates/pve-test/tenant-entry-web/render.py")]

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.path = Path(scratch.name)
        self.images = {
            key: f"{REGISTRY}{repository}@sha256:{index:064x}"
            for index, (key, repository) in enumerate((
                ("PORTAL_PATH_IMAGE", "portal-web"),
                ("JIANSHEN_PATH_IMAGE", "tianquan-jianshen-web"),
                ("YUHENG_PATH_IMAGE", "yuheng-web"),
                ("TIANSHU_PATH_IMAGE", "tianshu-web"),
            ), start=1)
        }

    def run_render(self, entry, output):
        image_file = self.path / "images.json"
        image_file.write_text(json.dumps(self.images))
        return subprocess.run(
            [sys.executable, "-S", *entry, "--images", str(image_file), "--output", str(output)],
            cwd=self.path, capture_output=True, text=True, check=False, timeout=10,
        )

    def test_profile_and_wrapper_produce_same_bundle_outside_repository(self):
        profile_output = self.path / "profile.yaml"
        wrapper_output = self.path / "wrapper.yaml"
        for entry, output in ((self.profile, profile_output), (self.wrapper, wrapper_output)):
            result = self.run_render(entry, output)
            self.assertEqual(result.returncode, 0, result.stderr)
        rendered = profile_output.read_text()
        self.assertEqual(profile_output.read_bytes(), wrapper_output.read_bytes())
        for image in self.images.values():
            self.assertIn(image, rendered)

    def test_rejects_existing_portal_root_artifact(self):
        legacy_manifest = (self.root / "overlays/pve-test/wave-a/web.yaml").read_text()
        old_image = re.search(rf"{re.escape(REGISTRY)}portal-web@sha256:[a-f0-9]{{64}}", legacy_manifest)
        self.assertIsNotNone(old_image)
        self.images["PORTAL_PATH_IMAGE"] = old_image[0]
        output = self.path / "should-not-exist.yaml"
        result = self.run_render(self.profile, output)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("must reference a separately built fixed-path image", result.stderr)
        self.assertFalse(output.exists())
