#!/usr/bin/env python3
"""Check tenant entry candidate isolation and four renderer cases locally."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from _frontend_profiles import PLATFORM_DEPLOY, phase_evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform-deploy', type=Path, default=PLATFORM_DEPLOY)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='Output JSON receipt')
    args = parser.parse_args()

    import yaml

    root = args.platform_deploy
    candidate=root/'candidates/pve-test/tenant-entry-web'
    objects=list(yaml.safe_load_all((candidate/'web-path.template.yaml').read_text()))
    assert len(objects)==10
    assert {o['kind'] for o in objects}=={'Deployment','Service','ConfigMap','CiliumNetworkPolicy'}
    legacy=[o for wave in ['wave-a','wave-b'] for o in yaml.safe_load_all((root/'overlays/pve-test'/wave/'web.yaml').read_text()) if o]
    old_names={(o['kind'],o['metadata'].get('namespace'),o['metadata']['name']) for o in legacy}
    assert not old_names.intersection((o['kind'],o['metadata'].get('namespace'),o['metadata']['name']) for o in objects)
    for d in [o for o in objects if o['kind']=='Deployment']:
        labels=d['spec']['template']['metadata']['labels'];name=d['metadata']['name'];selector=d['spec']['selector']['matchLabels']
        assert name.endswith('-web-path') and selector==labels and labels['stellar.io/entry-variant']=='tenant-path'
        service=next(o for o in objects if o['kind']=='Service' and o['metadata']['name']==name)
        assert service['spec']['selector']==labels
        for old in [o for o in legacy if o['kind']=='Service']:
            assert not all(labels.get(k)==v for k,v in old['spec']['selector'].items()), (name,old['metadata']['name'])
        assert 'runtime-config' not in json.dumps(d)
        assert set(v['name'] for v in d['spec']['template']['spec']['volumes'])=={'nginx-config'}
        assert d['metadata']['annotations']['stellar.io/build-base-path'] in ['/portal/','/jianshen/','/yuheng/','/tianshu/']
    nginx=next(o for o in objects if o['kind']=='ConfigMap')['data']['default.conf']
    assert '$request ' not in nginx and '$request_uri' not in nginx and '$args' not in nginx and '$http_' not in nginx
    assert 'error_log /dev/null crit;' in nginx and 'location ~ ^/assets/' in nginx
    assert 'location = /config.js { add_header Cache-Control "no-store" always; return 503; }' in nginx
    keys={'PORTAL_PATH_IMAGE':'portal-web','JIANSHEN_PATH_IMAGE':'tianquan-jianshen-web','YUHENG_PATH_IMAGE':'yuheng-web','TIANSHU_PATH_IMAGE':'tianshu-web'}
    images={k:'harbor.k8s.internal.egon.top/stellar-enclosure/'+v+'@sha256:'+str(i+1)*64 for i,(k,v) in enumerate(keys.items())}
    with tempfile.TemporaryDirectory() as directory:
        directory=Path(directory);config=directory/'images.json';config.write_text(json.dumps(images));output=directory/'rendered.yaml'
        cmd=[sys.executable,str(candidate/'render.py'),'--images',str(config),'--output',str(output)]
        subprocess.run(cmd,check=True,capture_output=True);assert '${' not in output.read_text();assert len(list(yaml.safe_load_all(output.read_text())))==10
        assert subprocess.run(cmd,capture_output=True).returncode!=0 # no overwrite
        output.unlink();images['PORTAL_PATH_IMAGE']='harbor.k8s.internal.egon.top/stellar-enclosure/portal-web:latest';config.write_text(json.dumps(images))
        assert subprocess.run(cmd,capture_output=True).returncode!=0
        images['PORTAL_PATH_IMAGE']=next(o for o in legacy if o['kind']=='Deployment' and o['metadata']['name']=='portal-web')['spec']['template']['spec']['containers'][0]['image'];config.write_text(json.dumps(images))
        assert subprocess.run(cmd,capture_output=True).returncode!=0
    baseline_path = args.baseline or phase_evidence(1, root) / 'baseline.json'
    baseline=json.loads(baseline_path.read_text())
    for p,digest in baseline['protectedFiles'].items():
        actual=root.parent/p
        assert hashlib.sha256(actual.read_bytes()).hexdigest()==digest,p
    for repo in ['tianquan-shoubing-service','tianquan-jianshen-service','tianshu-service','yuheng-service']:
        actual=root.parent/repo
        assert subprocess.check_output(['git','-C',str(actual),'rev-parse','HEAD'],text=True).strip()==baseline[repo]['head']
        assert subprocess.check_output(['git','-C',str(actual),'status','--porcelain'],text=True)==baseline[repo]['status']
    report={'status':'PASS','scope':'offline candidate templates; no images built, no Kubernetes API calls','objects':10,'deployments':4,'services':4,'gatewayOrRouteObjects':0,'rendererCases':4,'legacyOverlayFilesUnchanged':len(baseline['protectedFiles']),'phase2BackendRepositoriesUnchanged':4,'podReadinessObserved':False,'imageDigestFixtureOnly':True}
    args.output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))


if __name__ == '__main__':
    main()
