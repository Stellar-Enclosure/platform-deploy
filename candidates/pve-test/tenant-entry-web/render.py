#!/usr/bin/env python3
"""Compatibility entry point for the tenant-entry-web renderer."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
try:
    # Preserve exported names for existing runpy consumers.
    from tools.tenant_ingress.static import *  # noqa: F403
finally:
    sys.path.pop(0)

if __name__ == "__main__":
    main()
