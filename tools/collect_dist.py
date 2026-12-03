#!/usr/bin/env python3
"""Verify formal Nexus artifacts and copy them into ignored, separate candidate directories."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from _frontend_profiles import APPS, PHASES, REACT, SHARED, WORKSPACE, phase_evidence


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

def read(file):
    return json.loads(file.read_text())

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workdir',type=Path,required=True)
    parser.add_argument('--phase',type=int,choices=PHASES,required=True)
    parser.add_argument('--workspace',type=Path,default=WORKSPACE)
    parser.add_argument('--evidence-dir',type=Path,help='Directory containing browser-validation.json and receiving the collected evidence')
    args=parser.parse_args()
    workspace=args.workspace.resolve()
    evidence=args.evidence_dir or phase_evidence(args.phase, workspace / 'platform-deploy')
    versions=PHASES[args.phase]['versions']
    browser=read(evidence/'browser-validation.json');assert browser['mode']=='NEXUS_LOCKED' and browser['staticPathStatus']=='PASS'
    snapshot=read(args.workdir/'app-candidates.json');rows=[]
    for app,(repo,base) in APPS.items():
        source=args.workdir/'src'/repo;dist=source/'dist';primary=workspace/repo
        lock=read(source/'package-lock.json');manifest=read(source/'package.json');proof=next(row for row in browser['outcomes'] if row['app']==app)
        source_lock_sha=digest(source/'package-lock.json')
        assert digest(primary/'package-lock.json')==source_lock_sha
        if args.phase==1:
            assert source_lock_sha==proof['nexusLock']['sha256'], f'{app}: browser proof lock hash does not match the build'
            assert not proof['defaultIconProbes']
        assert (primary/'package.json').read_bytes()==(source/'package.json').read_bytes()
        assert (primary/'permission-toolchain.lock.json').read_bytes()==(source/'permission-toolchain.lock.json').read_bytes()
        packages=[]
        for name in [SHARED]+([REACT] if repo=='tianquan-jianshen-web' else []):
            installed=read(primary/'node_modules'/name/'package.json');entry=lock['packages']['node_modules/'+name]
            version=versions[name][1]
            assert installed['version']==entry['version']==manifest['dependencies'][name]==version
            assert entry['resolved'].startswith('https://nexus.svc.internal.egon.top/repository/npm-public/')
            assert re.fullmatch(r'sha512-[A-Za-z0-9+/]{86}==',entry['integrity'])
            packages.append({'name':name,'version':version,'resolved':entry['resolved'],'integrity':entry['integrity']})
        assert len([key for key in lock['packages'] if key.endswith('/'+SHARED)])==1
        before=read(workspace/'platform-deploy/evidence/pve-test/2026-12-01-idle-requests/artifacts'/repo/'artifact-record.json')
        record=read(source/'.generated/permissions/artifact-record.json');assert record['status']=='BUILT' and record['mode']=='PINNED_COMMIT'
        assert record['artifact']['commit']==snapshot[repo]['formalCandidateCommit']
        assert record['policyDigest']==before['policyDigest'] and record['metadataDigest']==before['metadataDigest']
        files=record['artifactFiles'];expected={f['path'] for f in files};actual={str(p.relative_to(dist)) for p in dist.rglob('*') if p.is_file()}
        assert expected==actual
        for file in files:assert digest(dist/file['path'])==file['sha256'],file['path']
        index=(dist/'index.html').read_text();refs=re.findall(r'(?:src|href)="([^"]+)"',index)
        assert refs and all(ref.startswith(base) for ref in refs),refs
        assert re.fullmatch(r'//[^\n]*\n',(dist/'config.js').read_text()), 'CONFIG_PLACEHOLDER_MUST_BE_COMMENT_ONLY'
        assert proof['authorizationRedirect']==base+'auth/oidc/callback/'+app+'-path-v1'
        assert all(path.startswith(base+'api/') for path in proof['api'])
        for p in [p for p in dist.rglob('*') if p.is_file() and p.suffix in ('.js','.json','.html')]:
            assert all(text not in p.read_text() for text in ['119667689788309504','portal.test.stellar.k8s.internal.egon.top','shoubing.test.stellar.k8s.internal.egon.top']),p
        destination=primary/f'.generated/tenant-ingress-phase{args.phase}/dist'
        assert not destination.is_symlink() and not destination.parent.is_symlink()
        if not destination.exists():shutil.copytree(dist,destination)
        assert {str(p.relative_to(destination)) for p in destination.rglob('*') if p.is_file()}==expected
        for file in files:assert digest(destination/file['path'])==file['sha256']
        subprocess.run(['git','-C',str(primary),'check-ignore','--quiet',str(destination/'index.html')],check=True)
        artifact_dir=evidence/'artifacts'/repo;artifact_dir.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source/'.generated/permissions/artifact-record.json',artifact_dir/'artifact-record.json')
        shutil.copy2(source/'.generated/permissions/manifest-v1.json',artifact_dir/'manifest-v1.json')
        shutil.copy2(source/'package-lock.json',artifact_dir/'package-lock.json')
        shutil.copy2(dist/'index.html',artifact_dir/'index.html')
        shutil.copy2(dist/'config.js',artifact_dir/'config.js')
        if args.phase==1:
            for suffix in ['nexus-build.log','nexus-npm-ci.log','primary-npm-ci.log']:
                shutil.copy2(args.workdir/(repo+'-'+suffix),artifact_dir/suffix)
        else:
            for suffix in ['build.log','npm-ci.log','primary-npm-ci.log']:
                raw_log=(args.workdir/(repo+'-'+suffix)).read_text()
                (artifact_dir/suffix).write_text('\n'.join(line.rstrip() for line in raw_log.splitlines())+'\n')
        rows.append({'app':app,'repository':repo,'base':base,'dist':str(destination),'isolatedBuildDist':str(dist),'formalCandidateCommit':record['artifact']['commit'],'files':len(files),'artifactDigest':record['artifactDigest'],'indexReferences':refs,'callback':proof['authorizationRedirect'],'apiRequests':proof['api'],'lockSha256':source_lock_sha,'sameLockInPrimaryAndIsolatedBuild':True,'primaryCleanNpmCi':'PASS','packages':packages,'policyAndMetadataUnchanged':True,'oldTenantDefaultsAbsent':True})
    report={'phase':args.phase,'status':'PASS','scope':'Actual formal Nexus-locked local builds; browser OAuth/API fixtures are not production backend acceptance','apps':rows,'newCandidateImagesBuilt':False,'staticCandidatesApplied':False,'oldRootBuildOutputOverwritten':False}
    if args.phase==1:
        report['phase2IssuerContractStatus']=browser['phase2ContractStatus']
    else:
        report['issuer']=browser['issuer']
    (evidence/'dist-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','apps':len(rows),'copiedDist':[r['dist'] for r in rows],'oldRootDistPreserved':True},ensure_ascii=False))

if __name__=='__main__':
    main()
