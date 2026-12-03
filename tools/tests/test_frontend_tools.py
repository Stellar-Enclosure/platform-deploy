"""Exercise both historical SDK and dist profiles with local fixtures."""
import base64
from hashlib import sha512
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))

import collect_dist
from _frontend_profiles import APPS, PHASES, REACT, SHARED
import nexus_sdk


def json_file(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content) + '\n')


def npm_url(package, version):
    return f'{nexus_sdk.BASE}/npm-public/{package}/-/{package.split("/")[-1]}-{version}.tgz'


class NexusProfileTest(unittest.TestCase):
    def test_verified_react_tarball_for_each_phase(self):
        for phase, profile in PHASES.items():
            with self.subTest(phase=phase), tempfile.TemporaryDirectory() as directory:
                shared = profile['versions'][SHARED][1]
                react = profile['versions'][REACT][1]
                manifest = {'name': REACT, 'version': react, 'dependencies': {SHARED: shared}}
                manifest_bytes = json.dumps(manifest).encode()
                stream = io.BytesIO()
                with tarfile.open(fileobj=stream, mode='w:gz') as archive:
                    entry = tarfile.TarInfo('package/package.json')
                    entry.size = len(manifest_bytes)
                    archive.addfile(entry, io.BytesIO(manifest_bytes))
                content = stream.getvalue()
                integrity = 'sha512-' + base64.b64encode(sha512(content).digest()).decode()
                record = {**manifest, 'gitHead': profile['commit'],
                          'dist': {'tarball': npm_url(REACT, react), 'integrity': integrity}}
                metadata = json.dumps({'versions': {react: record}}).encode()
                save = Path(directory) / 'receipts'

                with patch.object(nexus_sdk, 'read', side_effect=[metadata, content]):
                    row = nexus_sdk.read_package('npm-public', REACT, react, profile['commit'], 'fixture', shared, save)
                self.assertEqual((row['status'], row['sharedDependency']), ('verified', shared))
                self.assertEqual(next(save.glob('*.tgz')).read_bytes(), content)

                with patch.object(nexus_sdk, 'read', return_value=metadata) as read:
                    row = nexus_sdk.read_package('npm-public', REACT, react, profile['commit'], 'fixture', '0.0.0', save)
                self.assertEqual(row['status'], 'shared_dependency_mismatch')
                read.assert_called_once()


class FrontendDistProfileTest(unittest.TestCase):
    def fixture(self, root, phase):
        workdir = root / 'build'
        evidence = root / 'evidence'
        versions = PHASES[phase]['versions']
        outcomes = []
        candidates = {}
        for app, (repo, base) in APPS.items():
            dist = workdir / 'src' / repo / 'dist'
            dist.mkdir(parents=True)
            (dist / 'index.html').write_text(f'<link href="{base}favicon.png"><script src="{base}assets/main.js"></script>')
            (dist / 'config.js').write_text('// supplied at runtime\n')
            files = [{'path': file.name, 'sha256': collect_dist.digest(file)} for file in sorted(dist.iterdir())]
            record = {
                'status': 'BUILT', 'mode': 'PINNED_COMMIT', 'artifact': {'commit': 'fixture'},
                'metadataDigest': 'metadata', 'policyDigest': 'policy', 'artifactDigest': 'dist', 'artifactFiles': files,
            }
            json_file(dist.parent / '.generated/permissions/artifact-record.json', record)
            json_file(dist.parent / '.generated/permissions/manifest-v1.json', {})
            json_file(root / 'platform-deploy/evidence/pve-test/2026-12-01-idle-requests/artifacts' / repo / 'artifact-record.json', record)
            dependencies = {}
            lock = {'packages': {}}
            for package in (SHARED, REACT) if app == 'jianshen' else (SHARED,):
                version = versions[package][1]
                dependencies[package] = version
                lock['packages']['node_modules/' + package] = {
                    'version': version, 'integrity': 'sha512-' + 'A' * 86 + '==',
                    'resolved': npm_url(package, version),
                }
                json_file(root / repo / 'node_modules' / package / 'package.json', {'version': version})
            for checkout in (dist.parent, root / repo):
                json_file(checkout / 'package.json', {'dependencies': dependencies})
                json_file(checkout / 'package-lock.json', lock)
                json_file(checkout / 'permission-toolchain.lock.json', {})
            suffixes = ['nexus-build.log', 'nexus-npm-ci.log', 'primary-npm-ci.log'] if phase == 1 else ['build.log', 'npm-ci.log', 'primary-npm-ci.log']
            for suffix in suffixes:
                (workdir / (repo + '-' + suffix)).write_text('log text  \n')
            outcome = {'app': app, 'authorizationRedirect': base + 'auth/oidc/callback/' + app + '-path-v1', 'api': [base + 'api/v1/test']}
            if phase == 1:
                outcome.update({'nexusLock': {'sha256': collect_dist.digest(dist.parent / 'package-lock.json')}, 'defaultIconProbes': []})
            outcomes.append(outcome)
            candidates[repo] = {'formalCandidateCommit': 'fixture'}
        browser = {'mode': 'NEXUS_LOCKED', 'staticPathStatus': 'PASS', 'outcomes': outcomes}
        if phase == 1:
            browser['phase2ContractStatus'] = 'BLOCKED'
        else:
            browser['issuer'] = 'https://issuer.example.invalid'
        json_file(evidence / 'browser-validation.json', browser)
        json_file(workdir / 'app-candidates.json', candidates)
        return workdir, evidence

    def collect(self, root, phase, workdir, evidence):
        argv = ['collect_dist.py', '--phase', str(phase), '--workdir', str(workdir),
                '--workspace', str(root), '--evidence-dir', str(evidence)]
        with patch.object(sys, 'argv', argv), patch.object(collect_dist.subprocess, 'run') as git, patch('builtins.print'):
            collect_dist.main()
        self.assertEqual(git.call_count, 4)

    def test_collects_matching_profile_with_original_report_and_log_contract(self):
        for phase in (1, 2):
            with self.subTest(phase=phase), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                workdir, evidence = self.fixture(root, phase)
                self.collect(root, phase, workdir, evidence)
                report = json.loads((evidence / 'dist-validation.json').read_text())
                self.assertEqual(report['phase'], phase)
                self.assertEqual(len(report['apps']), 4)
                self.assertTrue((root / 'portal' / f'.generated/tenant-ingress-phase{phase}/dist/index.html').is_file())
                artifacts = evidence / 'artifacts/portal'
                if phase == 1:
                    self.assertEqual(report['phase2IssuerContractStatus'], 'BLOCKED')
                    self.assertNotIn('issuer', report)
                    self.assertEqual((artifacts / 'nexus-build.log').read_text(), 'log text  \n')
                else:
                    self.assertEqual(report['issuer'], 'https://issuer.example.invalid')
                    self.assertNotIn('phase2IssuerContractStatus', report)
                    self.assertEqual((artifacts / 'build.log').read_text(), 'log text\n')

    def test_phase1_rejects_browser_proof_from_another_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workdir, evidence = self.fixture(root, 1)
            browser_file = evidence / 'browser-validation.json'
            browser = json.loads(browser_file.read_text())
            browser['outcomes'][0]['nexusLock']['sha256'] = 'unrelated lock'
            json_file(browser_file, browser)
            command = [sys.executable, str(TOOLS / 'collect_dist.py'), '--phase', '1', '--workdir', str(workdir),
                       '--workspace', str(root), '--evidence-dir', str(evidence)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('portal: browser proof lock hash does not match the build', result.stderr)
            self.assertFalse((evidence / 'dist-validation.json').exists())
            self.assertFalse((root / 'portal/.generated').exists())



class BrowserCliTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is needed for the browser CLI')
    def test_phase2_resolves_repository_fixture_from_an_unrelated_cwd(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            json_file(root / 'package.json', {})
            playwright = root / 'node_modules/playwright'
            playwright.mkdir(parents=True)
            (playwright / 'index.js').write_text(
                "module.exports = {chromium: {launch() { throw new Error('mock launch after fixture read') }}};"
            )
            scratch = root / 'scratch'
            scratch.mkdir()
            env = {**os.environ, 'STELLAR_PHASE2_PLAYWRIGHT_ROOT': str(root), 'STELLAR_PHASE2_DIST_MAP': '{}'}
            env.pop('STELLAR_PHASE2_WORKSPACE_ROOT', None)
            result = subprocess.run(
                ['node', str(TOOLS / 'verify_frontend.mjs'), '--phase', '2'],
                cwd=scratch, env=env, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('mock launch after fixture read', result.stderr)


class DependencyLockProfileTest(unittest.TestCase):
    def test_updater_applies_each_exact_profile_and_rejects_the_other_receipt(self):
        for phase, profile in PHASES.items():
            with self.subTest(phase=phase), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                source_sdk = {'commit': 'old'}
                pinned_sdk = {'commit': profile['commit']}
                toolchain = {'mode': 'PINNED_COMMIT', 'sdk': pinned_sdk, 'nodeMajor': 24, 'contract': {'id': 'kept'}}
                json_file(root / 'toolchain.json', toolchain)
                published = {}
                for package, (_, new) in profile['versions'].items():
                    published[package] = {
                        'status': 'verified', 'version': new, 'gitHead': profile['commit'],
                        'integrity': 'sha512-' + 'A' * 86 + '==', 'tarball': npm_url(package, new),
                    }
                receipt = {'ready': True, 'commit': profile['commit'], 'registries': {
                    'npm-public': published, 'npm-hosted': published,
                }}
                json_file(root / 'nexus.json', receipt)
                for app, (repo, _) in APPS.items():
                    packages = (SHARED, REACT) if app == 'jianshen' else (SHARED,)
                    dependencies = {package: profile['versions'][package][0] for package in packages}
                    entries = {'': {'dependencies': dependencies}}
                    for package, old in dependencies.items():
                        entries['node_modules/' + package] = {'version': old}
                    if app == 'jianshen':
                        entries['node_modules/' + REACT]['dependencies'] = {SHARED: dependencies[SHARED]}
                    json_file(root / repo / 'package.json', {'private': True, 'dependencies': dependencies})
                    json_file(root / repo / 'package-lock.json', {'packages': entries})
                    json_file(root / repo / 'permission-toolchain.lock.json', {**toolchain, 'sdk': source_sdk})

                command = [sys.executable, str(TOOLS / 'update_formal_dependencies.py'), '--workspace', str(root),
                           '--nexus-receipt', str(root / 'nexus.json'), '--sdk-toolchain-lock', str(root / 'toolchain.json'), '--phase']
                portal_package = root / 'portal/package.json'
                before = portal_package.read_bytes()
                other_phase = 2 if phase == 1 else 1
                other = subprocess.run(command + [str(other_phase)], capture_output=True, text=True)
                self.assertNotEqual(other.returncode, 0)
                self.assertIn('VERIFIED_NEXUS_RECEIPT_REQUIRED', other.stderr)
                self.assertEqual(portal_package.read_bytes(), before)

                subprocess.run(command + [str(phase)], check=True, capture_output=True, text=True)
                for app, (repo, _) in APPS.items():
                    checkout = root / repo
                    manifest = json.loads((checkout / 'package.json').read_text())
                    lock = json.loads((checkout / 'package-lock.json').read_text())['packages']
                    for package, version in manifest['dependencies'].items():
                        self.assertEqual(version, profile['versions'][package][1])
                        self.assertEqual(lock['']['dependencies'][package], version)
                        self.assertEqual(lock['node_modules/' + package]['resolved'], npm_url(package, version))
                    self.assertEqual(json.loads((checkout / 'permission-toolchain.lock.json').read_text()), toolchain)


if __name__ == '__main__':
    unittest.main()
