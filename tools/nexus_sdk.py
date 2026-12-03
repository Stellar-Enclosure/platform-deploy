#!/usr/bin/env python3
"""Read both SDKs at exact versions from the private Nexus repository and proxy group."""

import argparse
import base64
import hashlib
import json
import os
import io
import tarfile
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from _frontend_profiles import PHASES, REACT, SHARED

BASE = 'https://nexus.svc.internal.egon.top/repository'
GROUPS = ('npm-hosted', 'npm-public')
SIZE_LIMIT = 64 * 1024 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect())


def read(url, authorization):
    request = urllib.request.Request(url, headers={'Authorization': authorization, 'Accept': '*/*'})
    with OPENER.open(request, timeout=12) as response:
        if response.url != url:
            raise RuntimeError('unexpected repository redirect')
        content = response.read(SIZE_LIMIT + 1)
        if len(content) > SIZE_LIMIT:
            raise RuntimeError('repository read exceeded the size limit')
        return content


def read_package(registry, package, version, commit, authorization, shared_version, save):
    metadata_url = f'{BASE}/{registry}/{urllib.parse.quote(package, safe="@")}'
    record = json.loads(read(metadata_url, authorization)).get('versions', {}).get(version)
    if record is None:
        return {'status': 'absent'}
    leaf = package.split('/')[-1]
    tarball = f'{BASE}/{registry}/{package}/-/{leaf}-{version}.tgz'
    integrity = record.get('dist', {}).get('integrity', '')
    if not (record.get('version') == version and record.get('name') == package and record.get('gitHead') == commit
            and record.get('dist', {}).get('tarball') == tarball and re.fullmatch(r'sha512-[A-Za-z0-9+/]{86}==', integrity)):
        return {'status': 'metadata_mismatch'}
    dependencies = record.get('dependencies', {})
    if package == REACT and dependencies.get(SHARED) != shared_version:
        return {'status': 'shared_dependency_mismatch'}
    try:
        content = read(tarball, authorization)
    except urllib.error.HTTPError as error:
        return {'status': 'tarball_unavailable', 'httpStatus': error.code}
    computed = 'sha512-' + base64.b64encode(hashlib.sha512(content).digest()).decode()
    if computed != integrity:
        return {'status': 'tarball_mismatch'}
    with tarfile.open(fileobj=io.BytesIO(content), mode='r:gz') as archive:
        member = archive.getmember('package/package.json')
        if member.size > 65536:
            raise RuntimeError('package manifest too large')
        manifest = json.load(archive.extractfile(member))
        if manifest.get('name') != package or manifest.get('version') != version:
            raise RuntimeError('tarball package manifest mismatch')
        if package == REACT and manifest.get('dependencies', {}).get(SHARED) != shared_version:
            raise RuntimeError('tarball shared dependency mismatch')
    save.mkdir(mode=0o700, exist_ok=True)
    if save.stat().st_uid != os.getuid() or save.stat().st_mode & 0o077:
        raise RuntimeError('tarball save directory must be private')
    (save / (registry + '-' + leaf + '-' + version + '.tgz')).write_bytes(content)
    row = {'status': 'verified', 'version': version, 'gitHead': commit,
           'integrity': integrity, 'tarball': tarball, 'bytes': len(content)}
    if package == REACT:
        row['sharedDependency'] = dependencies[SHARED]
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', type=int, choices=PHASES, required=True)
    parser.add_argument('commit', help='Exact lowercase Git commit SHA recorded in Nexus')
    parser.add_argument('--save-dir', type=pathlib.Path, help='Private directory for verified tarballs')
    args = parser.parse_args()
    commit = args.commit
    if re.fullmatch(r'[a-f0-9]{40}', commit) is None:
        parser.error('expected the exact lowercase Git commit SHA')
    profile = PHASES[args.phase]
    packages_to_verify = [(package, new) for package, (_, new) in profile['versions'].items()]
    shared_version = profile['versions'][SHARED][1]
    save = args.save_dir or pathlib.Path(f"/tmp/stellar-tenant-phase{args.phase}-nexus-{profile['commit'][:7]}")
    credentials = pathlib.Path.home() / '.cnpl-secrets' / 'nexus-reader.password'
    private = credentials.stat()
    if private.st_uid != os.getuid() or private.st_mode & 0o077:
        raise RuntimeError('Nexus reader file must be private')
    authorization = 'Basic ' + base64.b64encode(('cnpl-reader:' + credentials.read_text().strip()).encode()).decode()
    registries = {}
    for registry in GROUPS:
        packages = registries[registry] = {}
        for package, version in packages_to_verify:
            try:
                packages[package] = read_package(registry, package, version, commit, authorization, shared_version, save)
            except urllib.error.HTTPError as error:
                packages[package] = {'status': 'metadata_unavailable', 'httpStatus': error.code}
            except (urllib.error.URLError, TimeoutError):
                packages[package] = {'status': 'connection_unavailable'}
            except (TypeError, ValueError, RuntimeError):
                packages[package] = {'status': 'unexpected_repository_response'}
    ready = all(
        all(registries[group][package]['status'] == 'verified' for group in GROUPS)
        and registries[GROUPS[0]][package]['integrity'] == registries[GROUPS[1]][package]['integrity']
        for package, _ in packages_to_verify
    )
    print(json.dumps({'checkedAt': datetime.now(timezone.utc).isoformat(), 'commit': commit,
                      'ready': ready, 'registries': registries}, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(type(error).__name__)
