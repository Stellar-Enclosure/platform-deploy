"""Shared local inputs and validation for tenant ingress candidate profiles."""
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
CANDIDATES = ROOT / "candidates/pve-test"
OVERLAYS = ROOT / "overlays/pve-test"
WAVES = ("wave-a", "wave-b", "wave-c")


class Refusal(ValueError):
    """A rejected input or incompatible local baseline."""


def reject(condition, message):
    if condition:
        raise Refusal(message)


def immutable_image(value, repository):
    prefix = "harbor.k8s.internal.egon.top/stellar-enclosure/" + repository + "@sha256:"
    return isinstance(value, str) and re.fullmatch(re.escape(prefix) + r"[0-9a-f]{64}", value) is not None


def render_overlay(name, *, text=False):
    result = subprocess.run(["kubectl", "kustomize", str(OVERLAYS / name)], check=False,
                            capture_output=True, text=text, timeout=20)
    reject(result.returncode != 0, f"Local kustomize failed for {name}")
    return result.stdout
