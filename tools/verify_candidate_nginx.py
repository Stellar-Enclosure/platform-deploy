#!/usr/bin/env python3
"""Exercise the candidate Nginx ConfigMap locally with dummy assets and an OAuth callback."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from _frontend_profiles import PLATFORM_DEPLOY


TEMPLATE = PLATFORM_DEPLOY / 'candidates/pve-test/tenant-entry-web/web-path.template.yaml'
CASES = (
    ('health', 'GET', '/healthz', 200, None),
    ('missing dynamic config', 'GET', '/config.js', 503, 'no-store'),
    ('missing dynamic config HEAD', 'HEAD', '/config.js', 503, 'no-store'),
    ('API isolated from SPA', 'GET', '/api/v1/probe', 404, None),
    ('hashed asset', 'GET', '/assets/fixture-a1316e8f.js', 200, 'public, max-age=31536000, immutable'),
    ('missing asset', 'GET', '/assets/missing.js', 404, None),
    ('hidden asset', 'GET', '/assets/.hidden', 404, None),
    ('OAuth callback SPA', 'GET',
     '/auth/oidc/callback/portal-path-v1?code=FAKE_SENTINEL_CODE&state=FAKE_SENTINEL_STATE', 200, 'no-store'),
)

def request(port, method, path):
    try:
        with urlopen(Request(f'http://127.0.0.1:{port}{path}', method=method), timeout=2) as response:
            return response.status, response.headers.get('Cache-Control'), response.read()
    except HTTPError as error:
        with error:
            return error.code, error.headers.get('Cache-Control'), error.read()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--template', type=Path, default=TEMPLATE, help='Candidate YAML with the Nginx ConfigMap')
    args = parser.parse_args()

    import yaml

    template_bytes = args.template.read_bytes()
    configmaps = [doc for doc in yaml.safe_load_all(template_bytes) if doc and doc['kind'] == 'ConfigMap']
    assert len(configmaps) == 1 and configmaps[0]['metadata']['name'] == 'tenant-entry-path-nginx'
    config = configmaps[0]['data']['default.conf']
    version = subprocess.run(['nginx', '-v'], check=True, capture_output=True, text=True).stderr.strip()
    with tempfile.TemporaryDirectory(prefix='stellar-phase1-nginx-') as temporary:
        path = Path(temporary)
        (path / 'assets').mkdir()
        (path / 'assets' / 'fixture-a1316e8f.js').write_text('// dummy asset\n')
        (path / 'assets' / '.hidden').write_text('must never be served\n')
        (path / 'index.html').write_text('<html>Phase1 SPA fixture</html>\n')
        with socket.socket() as socket_probe:
            socket_probe.bind(('127.0.0.1', 0))
            port = socket_probe.getsockname()[1]
        config = config.replace('listen 8080 default_server;', f'listen 127.0.0.1:{port} default_server;')
        config = config.replace('root /srv/app;', f'root {path};')
        config = config.replace('access_log /dev/stdout tenant_path;', f'access_log {path}/access.log tenant_path;')
        (path / 'nginx.conf').write_text(
            f'pid {path}/nginx.pid;\nerror_log {path}/error.log;\nevents {{}}\nhttp {{\n{config}\n}}\n')
        command = ['nginx', '-p', str(path), '-c', str(path / 'nginx.conf')]
        subprocess.run(command + ['-t'], check=True, capture_output=True)
        process = subprocess.Popen(command + ['-g', 'daemon off;'], stderr=subprocess.PIPE)
        try:
            for _ in range(40):
                try:
                    assert request(port, 'GET', '/healthz')[0] == 200
                    break
                except URLError:
                    time.sleep(0.05)
            else:
                raise RuntimeError('Candidate Nginx did not initialize')
            evidence = []
            for name, method, resource, status, cache_control in CASES:
                observed, observed_cache, body = request(port, method, resource)
                assert (observed, observed_cache) == (status, cache_control), (name, observed, observed_cache)
                if method == 'HEAD':
                    assert not body, name
                if name == 'OAuth callback SPA':
                    assert b'Phase1 SPA fixture' in body, name
                evidence.append({'name': name, 'method': method, 'path': resource.split('?', 1)[0],
                                 'status': observed, 'cacheControl': observed_cache})
            log = (path / 'access.log').read_text()
            assert len(log.splitlines()) == len(CASES) - 1
            assert 'FAKE_SENTINEL_' not in log and '?' not in log
        finally:
            process.terminate()
            process.wait(timeout=3)
    template = args.template.resolve()
    if template.is_relative_to(PLATFORM_DEPLOY):
        template = template.relative_to(PLATFORM_DEPLOY)
    print(json.dumps({'scope': 'Local Nginx with candidate ConfigMap and dummy assets. Kubernetes is outside this check.',
                      'nginx': version, 'template': str(template),
                      'templateSha256': sha256(template_bytes).hexdigest(), 'syntaxValid': True,
                      'cases': evidence, 'callbackQueryAbsentFromAccessLog': True}, indent=2))

if __name__ == '__main__':
    main()
