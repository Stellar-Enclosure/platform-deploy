#!/usr/bin/env python3
"""Render local tenant ingress candidates using the selected profile."""
import argparse
from importlib import import_module

PROFILES = {
    "entry-web": "static",
    "phase4b": "phase4b",
    "phase4b15": "phase4b15",
}


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Pass PROFILE --help for the available inputs and outputs.",
    )
    parser.add_argument("profile", choices=PROFILES, metavar="PROFILE",
                        help="entry-web, phase4b, or phase4b15")
    parser.add_argument("profile_args", nargs=argparse.REMAINDER, help=argparse.SUPPRESS)
    args = parser.parse_args()
    package = f"{__package__}.tenant_ingress" if __package__ else "tenant_ingress"
    profile = import_module(f"{package}.{PROFILES[args.profile]}")
    profile.main(args.profile_args, prog=f"{parser.prog} {args.profile}")


if __name__ == "__main__":
    main()
