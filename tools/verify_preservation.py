#!/usr/bin/env python3
"""Check Phase 1 source, overlay and dist preservation against a Phase 2 baseline."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from _frontend_profiles import WORKSPACE, phase_evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=WORKSPACE)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--phase1-evidence', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='Output JSON receipt')
    args = parser.parse_args()
    root = args.workspace
    baseline = args.baseline or phase_evidence(2, root / 'platform-deploy') / 'baseline.json'
    phase1 = args.phase1_evidence or phase_evidence(1, root / 'platform-deploy')
    b=json.loads(baseline.read_text())
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    for group in ['preserveFiles','legacyOverlayFiles']:
        bad=[k for k,v in b[group].items() if not (root/k).is_file() or sha(root/k)!=v]
        assert not bad,bad
    old=[]
    for repo in ['portal','tianquan-jianshen-web','yuheng-web','tianshu-web']:
        r=json.loads((phase1/'artifacts'/repo/'artifact-record.json').read_text())
        for f in r['artifactFiles']:
            assert sha(root/repo/'.generated/tenant-ingress-phase1/dist'/f['path'])==f['sha256'],f
        unchanged=subprocess.check_output(['git','-C',str(root/repo),'rev-parse','HEAD'],text=True).strip()==b['repositories'][repo]['head']
        assert unchanged,repo
        old.append({'repository':repo,'phase1DistFiles':len(r['artifactFiles']),'headUnchanged':unchanged})
    report={'status':'PASS','preservedSourceAndCandidateFiles':len(b['preserveFiles']),'legacyOverlayFiles':len(b['legacyOverlayFiles']),'phase1Builds':old,'frontendSourceUncommitted':True}
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
