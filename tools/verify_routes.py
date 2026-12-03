#!/usr/bin/env python3
"""Verify tenant route matching and pinned CRD shapes locally."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

from _frontend_profiles import WORKSPACE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=WORKSPACE)
    parser.add_argument('--output', type=Path, required=True, help='Output JSON receipt')
    args = parser.parse_args()
    verify(args.workspace / 'platform-deploy', args.output)


def forbid_unknown(schema):
    if isinstance(schema, list):
        return [forbid_unknown(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    schema = {key: forbid_unknown(item) for key, item in schema.items()}
    if schema.get('type') == 'object' and schema.get('properties') and not schema.get('x-kubernetes-preserve-unknown-fields'):
        schema.setdefault('additionalProperties', False)
    return schema


def verify(platform_deploy, output):
    from jsonschema import Draft7Validator
    import yaml

    schema_dir = platform_deploy / 'evidence/pve-test/2026-12-02-tenant-ingress-phase2/schemas'
    root = platform_deploy / 'docs/egon/spec/2026-12-02-tenant-ingress-phase0'
    api_names = {'Gateway', 'HTTPRoute', 'ReferenceGrant', 'CiliumNetworkPolicy'}
    crds = [
        item
        for name in ('gateway-v1.6.3.yaml', 'cilium-network-policy-v1.20.5.yaml')
        for item in yaml.safe_load_all((schema_dir / name).read_text())
        if item and item['kind'] == 'CustomResourceDefinition' and item['spec']['names']['kind'] in api_names
    ]
    schemas = {(item['spec']['names']['kind'], version['name']): version['schema']['openAPIV3Schema']
               for item in crds for version in item['spec']['versions'] if version['served']}

    all_checked = Counter()
    for tenant, tenant_id, revision in (('test1', '119667689788309504', '20261202'), ('test2', '119667689788309505', '20261203')):
        rendered = subprocess.check_output(['envsubst', '${TENANT_CODE} ${TENANT_ID} ${REVISION}'],
                                           input=(root / 'httproute.template.yaml').read_bytes(),
                                           env={**os.environ, 'TENANT_CODE': tenant, 'TENANT_ID': tenant_id, 'REVISION': revision})
        assert b'${' not in rendered
        template = list(yaml.safe_load_all(rendered))
        prereqs = list(yaml.safe_load_all((root / 'gateway-prerequisites.template.yaml').read_text()))
        services = {(obj['metadata']['namespace'], obj['metadata']['name'], obj['spec']['ports'][0]['port']): obj
                    for f in [*(platform_deploy / 'overlays/pve-test').glob('wave-*/web.yaml'), *(platform_deploy / 'overlays/pve-test').glob('wave-*/services.yaml')]
                    for obj in yaml.safe_load_all(f.read_text()) if obj and obj['kind'] == 'Service'}
        services.update({(obj['metadata']['namespace'], obj['metadata']['name'], obj['spec']['ports'][0]['port']): obj
                         for obj in prereqs if obj['kind'] == 'Service'})
        grants = {(obj['metadata']['namespace'], target['name'])
                  for obj in prereqs if obj['kind'] == 'ReferenceGrant'
                  for source in obj['spec']['from'] for target in obj['spec']['to']
                  if source['namespace'] == 'stellar-tenant-entry-test' and source['kind'] == 'HTTPRoute' and target['kind'] == 'Service'}
        assert len(grants) == 10
        assert len(template) == 6
        for obj in template + prereqs:
            kind = obj['kind']
            if kind in api_names:
                validator = Draft7Validator(forbid_unknown(schemas[kind, obj['apiVersion'].split('/')[-1]]))
                errors = list(validator.iter_errors(obj))
                assert not errors, (obj['metadata'], [(error.json_path, error.message) for error in errors])
            all_checked[kind] += 1
            if kind != 'HTTPRoute':
                continue
            for rule in obj['spec']['rules']:
                filters = {audit['type']: audit for audit in rule['filters']}
                if 'RequestRedirect' in filters:
                    assert 'URLRewrite' not in filters and 'backendRefs' not in rule
                    assert filters['RequestRedirect']['requestRedirect']['statusCode'] == 302
                    if '/child-popup/' in rule['matches'][0]['path']['value']:
                        assert {item['name']: item['value'] for item in filters['ResponseHeaderModifier']['responseHeaderModifier']['set']} == {'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer'}
                    assert {match['method'] for match in rule['matches']} == {'GET', 'HEAD'}
                else:
                    headers = {header['name']: header['value'] for header in filters['RequestHeaderModifier']['requestHeaderModifier']['set']}
                    assert len(headers) == 3 and headers['X-Stellar-Tenant-Id'] == tenant_id and headers['X-Stellar-Entry-Revision'] == revision
                    assert headers['X-Stellar-App-Code'] in {'portal', 'tianshu', 'tianquan-jianshen', 'yuheng', 'tianquan-shoubing'}
                    for b in rule['backendRefs']:
                        assert (b['namespace'], b['name'], b['port']) in services
                        assert (b['namespace'], b['name']) in grants
                        assert b['port'] in (8080, 18128)
                modifier = filters.get('URLRewrite', {}).get('urlRewrite', {}).get('path', {})
                if modifier.get('type') == 'ReplacePrefixMatch':
                    assert len(rule['matches']) == 1 and rule['matches'][0]['path']['type'] == 'PathPrefix'

        def choose(host, url, method):
            request = urlsplit(url)
            candidates = []
            for obj in template:
                if host not in obj['spec']['hostnames']:
                    continue
                for rule in obj['spec']['rules']:
                    for pattern in rule['matches']:
                        exact = pattern['path']['type'] == 'Exact'
                        path = pattern['path']['value']
                        match = request.path == path if exact else path == '/' or request.path == path or request.path.startswith(path + '/')
                        if match and pattern.get('method', method) == method:
                            candidates.append(((exact, len(path), 'method' in pattern), rule, path))
            if not candidates:
                return None
            score, rule, match_path = max(candidates, key=lambda item: item[0])
            assert sum(candidate[0] == score for candidate in candidates) == 1, (host, url, method)
            filters = {audit['type']: audit for audit in rule['filters']}
            if 'RequestRedirect' in filters:
                path = filters['RequestRedirect']['requestRedirect']['path']['replaceFullPath']
                return 302, path, request.query
            modifier = filters.get('URLRewrite', {}).get('urlRewrite', {}).get('path', {})
            if modifier.get('type') == 'ReplaceFullPath':
                path = modifier['replaceFullPath']
            elif modifier.get('type') == 'ReplacePrefixMatch':
                path = (modifier['replacePrefixMatch'].rstrip('/') + request.path[len(match_path):]) or '/'
            else:
                path = request.path
            return rule['backendRefs'][0]['name'], path, request.query

        suffix = 'stellar.k8s.internal.egon.top'
        app = f'{tenant}.{suffix}'
        auth = f'auth-{tenant}.{suffix}'
        reject = ('tianshu-admin-tenant-entry', '/internal/public/tenant-ingress/reject', '')
        cases = [
            (app, '/', 'GET', (302, '/portal/', '')),
            (app, '/protal?next=a%2Fb', 'HEAD', (302, '/portal/', 'next=a%2Fb')),
            (app, '/protal', 'POST', reject),
            (app, '/protal/?q=x', 'GET', (302, '/portal/', 'q=x')),
            (app, '/protal/', 'PATCH', reject),
            (app, '/portal/api/v1/portal/applications', 'GET', ('tianquan-jianshen-tenant-entry', '/api/v1/portal/applications', '')),
            (app, '/portal/api/v1/portal/profile', 'PATCH', ('tianquan-shoubing-tenant-entry', '/api/v1/portal/profile', '')),
            (app, '/portal/api/v1/portal/files/avatar/123?s=x', 'GET', ('yaoguang-tenant-entry', '/api/v1/portal/files/avatar/123', 's=x')),
            (app, '/portal/api', 'GET', reject),
            (app, '/portal/api/v1/unknown', 'GET', reject),
            (app, '/jianshen/api/v1/roles', 'GET', ('tianquan-jianshen-tenant-entry', '/api/v1/roles', '')),
            (app, '/yuheng/api/v1/example', 'POST', ('yuheng-admin-tenant-entry', '/api/v1/example', '')),
            (app, '/tianshu/apps/id', 'HEAD', ('tianshu-web-path', '/apps/id', '')),
            (app, '/tianshu/apps', 'GET', ('tianshu-web-path', '/apps', '')),
            (app, '/tianshu/apps', 'POST', reject),
            (app, '/tianshu/api/v1/example', 'DELETE', ('tianshu-admin-tenant-entry', '/api/v1/example', '')),
            (app, '/unknown', 'GET', reject),
            (app, '/api/v1/portal/profile', 'GET', reject),
            (app, '/internal/public/tenant-ingress/config/portal.js', 'GET', reject),
            (app, '/actuator/health', 'GET', reject),
            (auth, '/login', 'GET', ('tianquan-shoubing-tenant-entry', '/login', '')),
            (auth, '/login', 'POST', ('tianquan-shoubing-tenant-entry', '/login', '')),
            (auth, '/auth/login', 'GET', reject),
            (auth, '/login', 'PUT', reject),
            (auth, '/oauth2/token', 'OPTIONS', ('tianquan-shoubing-tenant-entry', '/oauth2/token', '')),
            (auth, '/logout', 'GET', ('tianquan-shoubing-tenant-entry', '/logout', '')),
            (auth, '/logout', 'POST', ('tianquan-shoubing-tenant-entry', '/logout', '')),
            (auth, '/oauth2/portal-session/logout', 'POST', reject),
            (auth, '/oauth2/portal-session/logout', 'GET', reject),
            (auth, '/.well-known/openid-configuration', 'GET', ('tianquan-shoubing-tenant-entry', '/.well-known/openid-configuration', '')),
            (auth, '/auth-assets/stellar-login.css', 'HEAD', ('tianquan-shoubing-web', '/auth-assets/stellar-login.css', '')),
            (auth, '/auth-assets/foo.js', 'GET', reject),
            (auth, '/internal', 'GET', reject),
            (auth, '/actuator/health', 'GET', reject),
            (auth, '/platform/oauth2/token', 'POST', reject),
            (auth, f'/tenants/{tenant_id}/oauth2/token', 'POST', reject),
            (f'unknown.{suffix}', '/', 'GET', None),
            (f'portal.test.{suffix}', '/', 'GET', None),
            (f'shoubing.test.{suffix}', f'/tenants/{tenant_id}/oauth2/token', 'POST', None),
        ]
        app_specs = {'portal': ('portal-web-path', 'portal'), 'jianshen': ('tianquan-jianshen-web-path', 'tianquan-jianshen'),
                     'yuheng': ('yuheng-web-path', 'yuheng'), 'tianshu': ('tianshu-web-path', 'tianshu')}
        for code, (web, app_code) in app_specs.items():
            cases.extend([
                (app, f'/{code}', 'GET', (302, f'/{code}/', '')),
                (app, f'/{code}/', 'GET', (web, '/', '')),
                (app, f'/{code}/foo/bar', 'HEAD', (web, '/foo/bar', '')),
                (app, f'/{code}/assets/foo.js?s=1', 'GET', (web, '/assets/foo.js', 's=1')),
                (app, f'/{code}/config.js', 'HEAD', ('tianshu-admin-tenant-entry', f'/internal/public/tenant-ingress/config/{code}.js', '')),
                (app, f'/{code}/config.js/foo', 'GET', reject),
                (app, f'/{code}/config.js', 'POST', reject),
                (app, f'/{code}/internal/v1', 'GET', reject),
                (app, f'/{code}/auth/oidc/callback/invalid', 'GET', reject),
                (app, f'/{code}/auth/oidc/callback/{code}-path-v1?code=1', 'GET', (web, f'/auth/oidc/callback/{code}-path-v1', 'code=1')),
            ])
            if code != 'portal':
                child = f'/auth/oidc/child-popup/{app_code}/{code}-path-v1'
                cases.extend([
                    (app, f'{child}?code=x%2Fb&state=y', 'GET', (302, f'/portal{child}', 'code=x%2Fb&state=y')),
                    (app, f'/portal{child}?error=denied&state=y', 'GET', ('portal-web-path', child, 'error=denied&state=y')),
                    (app, f'{child}invalid', 'GET', reject),
                ])
        for code, web in [('jianshen', 'tianquan-jianshen-web-path'), ('yuheng', 'yuheng-web-path')]:
            path = f'/{code}/auth/standalone/{code}-path-v1'
            cases.extend([(app, path, 'GET', (web, f'/auth/standalone/{code}-path-v1', '')),
                          (app, path+'?returnTo=%2Fdeep', 'HEAD', (web, f'/auth/standalone/{code}-path-v1', 'returnTo=%2Fdeep')),
                          (app, path, 'POST', reject), (app, path+'/', 'GET', reject),
                          (app, path+'/child', 'GET', reject), (app, path+'-wrong', 'GET', reject),
                          (app, f'/{code}/auth/standalone/unregistered', 'GET', reject)])
        for host, url, method, expected in cases:
            actual = choose(host, url, method)
            assert expected == actual, (host, url, method, actual, expected)
        all_checked['HTTP matching cases'] += len(cases)

    for local in re.findall(r'\]\((\.{2}/[^)#]+)', (root / 'routes.md').read_text()):
        assert (root / local).is_file(), (root / local).resolve()
    report = {'checkedAt': datetime.now(timezone.utc).isoformat(), 'scope':'Offline CRD and route matching only; no cluster calls', 'checks': dict(all_checked), 'result':'PASS'}
    output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
