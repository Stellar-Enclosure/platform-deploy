#!/usr/bin/env python3
"""Replay read-only preservation and frozen-contract checks without environment access.

Receipts are written only beside this file. Node, uv and the existing Phase 0
offline Python cache are required. No cluster, database, service or registry is
contacted. The protected Phase 1-3 evidence remains an input, never an output.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import subprocess
import tempfile

EVIDENCE = Path(__file__).resolve().parent
WORKSPACE = EVIDENCE.parents[3]
PHASE2 = EVIDENCE.parent / '2026-12-02-tenant-ingress-phase2'
STARTER = (Path(os.environ.get('PHASE3_MAVEN_REPO', str(Path.home() / 'maven/repository')))
           / 'top/egon/stellar-enclosure-tianquan-shoubing-starter/0.0.1/'
           'stellar-enclosure-tianquan-shoubing-starter-0.0.1.jar')
ORIGINAL_STARTER_SHA256 = '043f57f2a1a608230dedc327c692d4d2653a0075ff4a9969b13413adf6c391b4'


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
        status = subprocess.check_output(
            ['git', '-C', str(root), 'status', '--porcelain=v1', '--untracked-files=normal'], text=True).strip()
        assert head == baseline['repositories'][repo]['head'], (repo, 'HEAD changed')
        assert status == baseline['repositories'][repo]['status'].strip(), (repo, 'source status changed')
        record = json.loads((EVIDENCE.parent / '2026-12-02-tenant-ingress-phase1'
                             / 'artifacts' / repo / 'artifact-record.json').read_text())
        for item in record['artifactFiles']:
            assert sha(root / '.generated/tenant-ingress-phase1/dist' / item['path']) == item['sha256'], (repo, item['path'])
        frontends.append({'repository': repo, 'head': head, 'headUnchanged': True,
                          'sourceStatusUnchanged': True, 'phase1DistFiles': len(record['artifactFiles'])})
    baseline_head = baseline['repositories']['platform-deploy']['head']
    frozen = []
    for name in ['tenant-ingress.schema.json', 'httproute.template.yaml']:
        relative = 'docs/egon/spec/2026-12-02-tenant-ingress-phase0/' + name
        original = subprocess.check_output(['git', '-C', str(WORKSPACE / 'platform-deploy'),
                                            'show', baseline_head + ':' + relative])
        current = WORKSPACE / 'platform-deploy' / relative
        assert hashlib.sha256(original).hexdigest() == sha(current), (name, 'frozen contract changed')
        frozen.append({'path': relative, 'sha256': sha(current)})
    assert sha(STARTER) == ORIGINAL_STARTER_SHA256, 'original Phase 3 Maven Starter overwritten'
    write('preservation.json', {'result': 'PASS', 'checkedAtUtc': datetime.now(timezone.utc).isoformat(),
                               'protectedFileCount': len(baseline['protectedFiles']), 'changedProtectedFiles': [],
                               'frontendWorkRemainsUncommitted': True, 'frontends': frontends,
                               'frozenArtifacts': frozen, 'originalStarterSha256': sha(STARTER)})


def offline_contracts():
    javascript = (PHASE2 / 'verify-contract.cjs').read_text()
    needle = "path.join(__dirname,'schema-validation.json')"
    assert javascript.count(needle) == 1
    javascript = javascript.replace(needle, 'path.join(' + json.dumps(str(EVIDENCE)) + ",'schema-validation.json')")
    subprocess.run(['node', '-e', javascript], cwd=WORKSPACE, check=True)
    source = (PHASE2 / 'verify-routes.py').read_text()
    needle = "(evidence / 'route-validation.json')"
    assert source.count(needle) == 1
    source = source.replace(needle, "(Path(" + repr(str(EVIDENCE)) + ") / 'route-validation.json')")
    with tempfile.TemporaryDirectory(prefix='tenant-ingress-phase4a-offline-') as scratch:
        runner = Path(scratch) / 'routes.py'
        runner.write_text('__file__ = ' + repr(str(PHASE2 / 'verify-routes.py')) + '\n' + source)
        cache = os.environ.get('UV_CACHE_DIR', '/tmp/stellar-phase0-uv-cache')
        subprocess.run(['uv', 'run', '--cache-dir', cache, '--offline', '--with', 'jsonschema==4.26.0',
                        '--with', 'pyyaml==6.0.4', 'python', str(runner)], cwd=WORKSPACE, check=True)
    print('Input source SHA-256:', sha(PHASE2 / 'verify-contract.cjs'), sha(PHASE2 / 'verify-routes.py'))


if __name__ == '__main__':
    preserve()
    offline_contracts()
    print('PASS: 4A preservation, original Maven Starter, frozen Schema and route fixtures')
