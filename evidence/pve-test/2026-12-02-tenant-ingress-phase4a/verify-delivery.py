#!/usr/bin/env python3
"""Compatibility entry point for the historical delivery command."""

from pathlib import Path
import sys


if __name__ == "__main__":
    evidence = Path(__file__).resolve().parent
    sys.path.insert(0, str(evidence.parents[2] / "tools"))
    from verify_delivery import main

    raise SystemExit(main(default_phase="phase4a", default_output=evidence, frozen_default=True))
