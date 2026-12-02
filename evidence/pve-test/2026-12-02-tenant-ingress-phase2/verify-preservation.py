#!/usr/bin/env python3
"""Read-only Phase 1 source/overlay/dist checks; writes only this evidence receipt."""
from pathlib import Path
import json, hashlib, subprocess
root=Path(__file__).resolve().parents[4]
e=Path(__file__).resolve().parent
b=json.loads((e/'baseline.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for group in ['preserveFiles','legacyOverlayFiles']:
    bad=[k for k,v in b[group].items() if not (root/k).is_file() or sha(root/k)!=v]
    assert not bad,bad
old=[]
for repo in ['portal','tianquan-jianshen-web','yuheng-web','tianshu-web']:
    r=json.loads((root/'platform-deploy/evidence/pve-test/2026-12-02-tenant-ingress-phase1/artifacts'/repo/'artifact-record.json').read_text())
    for f in r['artifactFiles']:
        assert sha(root/repo/'.generated/tenant-ingress-phase1/dist'/f['path'])==f['sha256'],f
    unchanged=subprocess.check_output(['git','-C',str(root/repo),'rev-parse','HEAD'],text=True).strip()==b['repositories'][repo]['head']
    assert unchanged,repo
    old.append({'repository':repo,'phase1DistFiles':len(r['artifactFiles']),'headUnchanged':unchanged})
report={'status':'PASS','preservedSourceAndCandidateFiles':len(b['preserveFiles']),'legacyOverlayFiles':len(b['legacyOverlayFiles']),'phase1Builds':old,'frontendSourceUncommitted':True}
(e/'preservation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
