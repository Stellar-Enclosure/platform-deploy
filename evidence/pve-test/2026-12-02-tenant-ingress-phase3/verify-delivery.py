#!/usr/bin/env python3
"""Read-only Phase3 inputs; generated receipts are confined to this evidence directory.

Requires Node, uv, envsubst and the existing offline Phase0 validator cache.
Does not contact Kubernetes, application endpoints, databases or package repositories.
"""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone

EVIDENCE = Path(__file__).resolve().parent
WORKSPACE = EVIDENCE.parents[3]
PHASE2 = EVIDENCE.parent / '2026-12-02-tenant-ingress-phase2'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    (EVIDENCE / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def preserve():
    baseline = json.loads((EVIDENCE / 'baseline.json').read_text())
    mismatches = [name for name, digest in baseline['protectedFiles'].items()
                  if not (WORKSPACE / name).is_file() or sha(WORKSPACE / name) != digest]
    assert not mismatches, ('protected files changed', mismatches)
    frontends = []
    for repo in ['portal', 'tianquan-jianshen-web', 'yuheng-web', 'tianshu-web']:
        root = WORKSPACE / repo
        head = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
        status = subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain=v1', '--untracked-files=all'], text=True).strip()
        assert head == baseline['repositories'][repo]['head'], (repo, 'HEAD changed')
        assert status == baseline['repositories'][repo]['status'].strip(), (repo, 'worktree status changed')
        artifact = json.loads((EVIDENCE.parent / '2026-12-02-tenant-ingress-phase1' / 'artifacts' / repo / 'artifact-record.json').read_text())
        for item in artifact['artifactFiles']:
            assert sha(root / '.generated/tenant-ingress-phase1/dist' / item['path']) == item['sha256'], (repo, item['path'])
        frontends.append({'repository': repo, 'head': head, 'headUnchanged': True,
                          'sourceStatusUnchanged': True, 'phase1DistFiles': len(artifact['artifactFiles'])})
    write('preservation.json', {'result': 'PASS', 'checkedAtUtc': datetime.now(timezone.utc).isoformat(),
                               'protectedFileCount': len(baseline['protectedFiles']), 'changedProtectedFiles': [],
                               'frontendWorkRemainsUncommitted': True, 'frontends': frontends})


def offline_contracts():
    # Replay approved, previously delivered test sources. Change only where their generated receipts go.
    javascript = (PHASE2 / 'verify-contract.cjs').read_text()
    needle = "path.join(__dirname,'schema-validation.json')"
    assert javascript.count(needle) == 1
    javascript = javascript.replace(needle, 'path.join(' + json.dumps(str(EVIDENCE)) + ",'schema-validation.json')")
    subprocess.run(['node', '-e', javascript], cwd=WORKSPACE, check=True)
    source = (PHASE2 / 'verify-routes.py').read_text()
    needle = "(evidence / 'route-validation.json')"
    assert source.count(needle) == 1
    source = source.replace(needle, "(Path(" + repr(str(EVIDENCE)) + ") / 'route-validation.json')")
    with tempfile.TemporaryDirectory(prefix='tenant-ingress-offline-') as scratch:
        runner = Path(scratch) / 'routes.py'
        runner.write_text('__file__ = ' + repr(str(PHASE2 / 'verify-routes.py')) + '\n' + source)
        cache = os.environ.get('UV_CACHE_DIR', '/tmp/stellar-phase0-uv-cache')
        subprocess.run(['uv', 'run', '--cache-dir', cache, '--offline', '--with', 'jsonschema==4.26.0',
                        '--with', 'pyyaml==6.0.4', 'python', str(runner)], cwd=WORKSPACE, check=True)
    print('Input source SHA-256:', sha(PHASE2 / 'verify-contract.cjs'), sha(PHASE2 / 'verify-routes.py'))


if __name__ == '__main__':
    preserve()
    offline_contracts()
    print('PASS: protected sources, original dist, frozen Schema and route fixtures')
