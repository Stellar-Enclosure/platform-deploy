"""Versions and paths shared by the Phase 1 and Phase 2 frontend tools."""
from pathlib import Path

PLATFORM_DEPLOY = Path(__file__).resolve().parents[1]
WORKSPACE = PLATFORM_DEPLOY.parent
SHARED = '@stellar-enclosure/stellar-enclosure-web-shared'
REACT = '@stellar-enclosure/stellar-enclosure-tianquan-jianshen-react-sdk'
APPS = {
    'portal': ('portal', '/portal/'),
    'jianshen': ('tianquan-jianshen-web', '/jianshen/'),
    'yuheng': ('yuheng-web', '/yuheng/'),
    'tianshu': ('tianshu-web', '/tianshu/'),
}
PHASES = {
    1: {
        'commit': '7c7ace349a40903b41d3693360dbae1d872a6a7a',
        'versions': {SHARED: ('0.1.9', '0.1.10'), REACT: ('0.1.3', '0.1.4')},
    },
    2: {
        'commit': '6322918b6d8f633e963deafa42e1bb82f2827df3',
        'versions': {SHARED: ('0.1.10', '0.1.11'), REACT: ('0.1.4', '0.1.5')},
    },
}


def phase_evidence(phase, platform_deploy=PLATFORM_DEPLOY):
    return platform_deploy / 'evidence/pve-test' / f'2026-12-02-tenant-ingress-phase{phase}'
