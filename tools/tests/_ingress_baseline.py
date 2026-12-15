"""Run current ingress renderers against the topology reviewed for Phase 4B."""
import io
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile


ROOT = Path(__file__).resolve().parents[2]
# This revision introduced the replica counts in the Phase 4B-1.5 test.
# The later Tianquan cutover and namespace merge removed the tested services.
REVISION = "db1b38b59aabbdb44b8c4e78b130d6a8ead70f2a"
PARTS = ("shared", "wave-a", "wave-b", "wave-c")


def ingress_checkout(test_class):
    """Stage only historical data. Execute the wrappers and code under test."""
    work = tempfile.TemporaryDirectory(prefix="ingress-replay-")
    test_class.addClassCleanup(work.cleanup)
    root = Path(work.name) / "platform-deploy"
    root.mkdir()
    result = subprocess.run(
        ["git", "-C", str(ROOT), "archive", "--format=tar", REVISION, "--",
         *(f"overlays/pve-test/{part}" for part in PARTS)],
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"},
        capture_output=True, check=False,
    )
    if result.returncode:
        raise RuntimeError(
            f"Offline ingress tests require local Git revision {REVISION}. "
            f"Check the checkout depth. {result.stderr.decode(errors='replace').strip()}"
        )
    with tarfile.open(fileobj=io.BytesIO(result.stdout), mode="r:") as archive:
        archive.extractall(root, filter="data")

    # The CLI and wrappers resolve inputs relative to their real paths. Keep
    # the temporary tree separate from the developer's active overlay files.
    shutil.copytree(ROOT / "tools/tenant_ingress", root / "tools/tenant_ingress",
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copyfile(ROOT / "tools/render_tenant_ingress.py", root / "tools/render_tenant_ingress.py")
    (root / "docs").symlink_to(ROOT / "docs", target_is_directory=True)
    for profile in ("tenant-entry-web", "tenant-ingress-phase4b", "tenant-ingress-phase4b15"):
        folder = Path("candidates/pve-test") / profile
        (root / folder).mkdir(parents=True)
        for source in [ROOT / folder / "render.py", *(ROOT / folder).glob("*.template.*")]:
            shutil.copyfile(source, root / folder / source.name)
    return root
