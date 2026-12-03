#!/usr/bin/env python3
"""Update only approved frontend SDK pins after verified, real Nexus readback."""
import argparse
import json
from pathlib import Path
import re

from _frontend_profiles import APPS, PHASES, REACT, SHARED, WORKSPACE


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--nexus-receipt',type=Path,required=True)
    parser.add_argument('--sdk-toolchain-lock',type=Path,required=True)
    parser.add_argument('--phase',type=int,choices=PHASES,required=True)
    parser.add_argument('--workspace',type=Path,default=WORKSPACE)
    args=parser.parse_args();workspace=args.workspace.resolve()
    profile=PHASES[args.phase]
    versions=profile['versions']
    commit=profile['commit']
    receipt=json.loads(args.nexus_receipt.read_text())
    assert receipt['ready'] is True and receipt['commit']==commit,'VERIFIED_NEXUS_RECEIPT_REQUIRED'
    published=receipt['registries']['npm-public'];hosted=receipt['registries']['npm-hosted']
    for package,(_,version) in versions.items():
        row=published[package]
        assert row['status']=='verified' and row['version']==version and row['gitHead']==commit
        assert re.fullmatch(r'sha512-[A-Za-z0-9+/]{86}==',row['integrity'])
        assert row['integrity']==hosted[package]['integrity']
        assert row['tarball']==f'https://nexus.svc.internal.egon.top/repository/npm-public/{package}/-/{package.split("/")[-1]}-{version}.tgz'
    toolchain=json.loads(args.sdk_toolchain_lock.read_text())
    assert toolchain['mode']=='PINNED_COMMIT' and toolchain['sdk']['commit']==commit and toolchain['nodeMajor']==24
    edits=[]
    for repo, _ in APPS.values():
        root=workspace/repo;package_file=root/'package.json';lock_file=root/'package-lock.json';tool_file=root/'permission-toolchain.lock.json'
        package=json.loads(package_file.read_text());lock=json.loads(lock_file.read_text());tool=json.loads(tool_file.read_text())
        assert package['private'] is True
        for name,(old,new) in versions.items():
            if name not in package['dependencies']:
                assert name==REACT and repo!='tianquan-jianshen-web'
                continue
            assert package['dependencies'][name] in (old,new)
            assert lock['packages']['']['dependencies'][name]==package['dependencies'][name]
            entry=lock['packages']['node_modules/'+name]
            assert entry['version']==package['dependencies'][name]
            package['dependencies'][name]=new;lock['packages']['']['dependencies'][name]=new
            entry.update(version=new,resolved=published[name]['tarball'],integrity=published[name]['integrity'])
            if name==REACT:
                assert entry['dependencies'][SHARED] in versions[SHARED]
                entry['dependencies'][SHARED]=versions[SHARED][1]
        assert tool['contract']==toolchain['contract'],'PERMISSION_CONTRACT_CHANGED'
        tool['sdk']=toolchain['sdk']
        edits.extend([(package_file,package),(lock_file,lock),(tool_file,tool)])
    # Validate every target first. No registry writes, downloads, Git operations or builds here.
    for file,value in edits:
        file.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
        print(file.relative_to(workspace))

if __name__=='__main__':
    main()
