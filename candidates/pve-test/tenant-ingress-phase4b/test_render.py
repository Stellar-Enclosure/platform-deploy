#!/usr/bin/env python3
"""Compatibility entry point for the tenant-ingress-phase4b offline tests."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
try:
    # Preserve exported names for existing runpy consumers.
    from tools.tests.test_render_tenant_ingress_phase4b import *  # noqa: F403
finally:
    sys.path.pop(0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
