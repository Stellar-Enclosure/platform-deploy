"""Execute exactly one approved native Fix Owner scope CAS via the existing owner Job template."""
import argparse
import base64
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import window

ORIGINAL=HERE.parent/'native-owner'
CONTRACT='LIVE_TOKEN_FENCE_PROOF_V2'
PACKAGE='top.egon.cola.platform.tianquan.shoubing.admin.support.bootstrap'
STEPS=['tianshu','jianshen','tianshu-shoubing','tianshu-jianshen','jianshen-shoubing']
NS='stellar-permission-test'
JAVA_LAUNCHER='org.springframework.boot.loader.launch.PropertiesLauncher'
FIX_RUN="""umask 077
rc=0
java -Duser.name=10001 -XX:ActiveProcessorCount=2 -Xmx456m -Dloader.path=/private/owner.jar \
  -Dloader.main=top.egon.cola.platform.tianquan.shoubing.admin.support.bootstrap.OwnerScopeCommand \
  -cp /app/app.jar org.springframework.boot.loader.launch.PropertiesLauncher execute /private "$1" "$2" "$3" \
  >/private/owner.log 2>&1 || rc=$?
printf '%s\n' "$rc" >/private/result.tmp
mv /private/result.tmp /private/result
while test ! -f /private/release; do sleep 1; done
exit "$rc"
"""


def driver():
    spec=spec_from_file_location('existing_owner_job',ORIGINAL/'owner-job.py')
    owner=module_from_spec(spec)
    spec.loader.exec_module(owner)
    return owner


def plan_args(release,case,approved_helper_sha):
    app=Path(release['shouExecutable'])
    helper=HERE/'FixOwnerScopeLiveCas.jar'
    window.check(window.sha_file(app)==release['shouExecutableSha256']
                 and window.HEX.fullmatch(approved_helper_sha) and window.sha_file(helper)==approved_helper_sha, 'SEALED_FIX_OWNER_EXECUTABLE_REQUIRED')
    return ['java',f'-Dloader.path={helper}',f'-Dloader.main={PACKAGE}.OwnerScopeCommand','-cp',str(app),JAVA_LAUNCHER,
            'plan',str(case)]


def manifest(owner,release,case,args,plan):
    plan_args(release,case,args.helper_sha256)
    review=window.doc(case/'anchor-review.json')
    window.check(plan['ownerScopeContract']==CONTRACT and plan['maximumCasAttempts']==4
                 and review['commandSha256']==args.approved_plan_sha
                 and window.digest(window.private(case/'version-anchor.json',16384))==args.anchor_sha256==review['anchorSha256']
                 and window.HEX.fullmatch(review['priorUncommittedProofSha256']),
                 'EXACT_REVIEWED_LIVE_CAS_BASELINE_REQUIRED')
    conn=window.doc(args.connection,16384)
    command=window.doc(case/'command.json',65536)
    op=command['operationId']
    window.check(op==args.confirm_operation and command['tenantId']=='119667689788309504'
                 and command['databaseOid']=='17153' and conn['databaseOid']=='17153'
                 and conn['idMachineId']==722 and conn['platformManagementTenantId']==119667689788309504
                 and conn['passwordFile']=='/private/db.password' and conn['keyFile']=='/private/kek',
                 'EXACT_SHOU_OWNER_CASE_AND_CONNECTION_REQUIRED')
    window.check(plan['sha256']==args.approved_plan_sha==window.digest(window.private(case/'command.json',65536))
                 and plan['steps']==(STEPS if command['direction']=='ADD' else list(reversed(STEPS)))
                 and args.step in plan['steps'],'EXACT_APPROVED_FIX_NATIVE_PLAN_REQUIRED')
    name=f'b2fix-{args.step}-{op[:12]}'
    annotation={'stellar.io/owner-operation-id':op}
    meta={'name':name,'namespace':NS,'annotations':annotation}
    secret_name=name+'-input'
    read_files={'owner.jar':window.private(HERE/'FixOwnerScopeLiveCas.jar',16*1024*1024),
                'command.json':window.private(case/'command.json',65536),
                'version-anchor.json':window.private(case/'version-anchor.json',16384),
                'connection.json':window.private(args.connection,16384)}
    for before in plan['steps'][:plan['steps'].index(args.step)]:
        verify_done(window.doc(case/(before+'.done.json'),8192),command,args,before)
        read_files[before+'.done.json']=window.private(case/(before+'.done.json'),8192)
    template=deepcopy(window.doc(ORIGINAL/'base-template.json'))
    pod=template['spec']
    window.check(pod['automountServiceAccountToken'] is False and pod['securityContext']['runAsUser']==10001,
                 'ORIGINAL_OWNER_WORKLOAD_GUARD_REQUIRED')
    volumes={v['name']:v for v in pod['volumes']}
    window.check(volumes['trust']['configMap']['name']=='stellar-internal-ca'
                 and volumes['private']['emptyDir']['medium']=='Memory','ORIGINAL_PRIVATE_MEMORY_AND_TRUST_REQUIRED')
    volumes['inputs']['projected']['sources']=[{'secret':{'name':secret_name}},
         {'secret':{'name':'shoubing-pg-migrate-auth','items':[{'key':'password','path':'db.password'}]}},
         {'secret':{'name':'stellar-test-shoubing-kek','items':[{'key':'key','path':'kek'}]}}]
    projected=sorted(set(read_files)|{'db.password','kek'})
    window.check(all(re.fullmatch(r'[a-z][a-z.-]{1,69}',f) for f in projected),'OWNER_INPUT_FILENAME_REQUIRED')
    [init]=pod['initContainers']
    init.update(image=release['shouImage'],args=['umask 077; install -d -m 0700 /work/private; install -m 0600 '+
                 ' '.join('/input/'+f for f in projected)+' /work/private/'])
    [work]=pod['containers']
    work.update(image=release['shouImage'],name='owner',command=['/bin/sh','-ec'],args=[FIX_RUN,'owner',args.step,plan['sha256'],args.anchor_sha256])
    work['resources']={'requests':{'cpu':'100m','memory':'384Mi'},'limits':{'cpu':'1','memory':'768Mi'}}
    next(m for m in work['volumeMounts'] if m['name']=='private')['readOnly']=False
    template['metadata']={'labels':{'app.kubernetes.io/name':name,'access.platform-data.egon.top/pg-test':'true'}}
    job={'apiVersion':'batch/v1','kind':'Job','metadata':meta,
         'spec':{'activeDeadlineSeconds':900,'backoffLimit':0,'template':template}}
    secret={'apiVersion':'v1','kind':'Secret','type':'Opaque','immutable':True,'metadata':{**meta,'name':secret_name},
            'data':{k:base64.b64encode(v).decode() for k,v in read_files.items()}}
    return job, secret, command


def execute(owner,case,args,state,release,job,secret,command):
    owner.SSH=window.transport(state)
    owner.guard()
    name,sname=job['metadata']['name'],secret['metadata']['name']
    op=command['operationId']
    window.check(window.doc(case/'anchor-review.json')['windowT0']==state['T0'], 'CURRENT_WINDOW_ANCHOR_REQUIRED')
    window.check(owner.owned('job',name,op) is None and owner.owned('secret',sname,op) is None,
                 'EXISTING_FIX_OWNER_JOB_STOP_READ_ONLY')
    ledger=HERE.parent/'mutation-once'
    window.private_dir(ledger)
    window.write(ledger/f'fix-live-cas-{op}-{args.step}',
                 {'windowT0':state['T0'],'operationId':op,'step':args.step,'commandDigest':args.approved_plan_sha})
    owner.kube('create','--dry-run=server','-f','-',body=owner.raw(secret))
    owner.kube('create','--dry-run=server','-f','-',body=owner.raw(job))
    fresh,_,_=window.live_window('NATIVE_OWNER_FIX_SCOPES',args.permit,command['direction']=='ADD')
    window.check(fresh['T0']==state['T0'] and fresh.get('operationalHold') is None, 'ACTIVE_OWNER_WINDOW_CHANGED')
    owner.kube('create','-f','-',body=owner.raw(secret))
    suid=owner.owned('secret',sname,op)
    owner.kube('create','-f','-',body=owner.raw(job))
    juid=owner.owned('job',name,op)
    window.check(suid and juid,'FIX_OWNER_UID_UNKNOWN_KEEP_EXISTING_RESOURCES')
    for _ in range(100):
        pods=json.loads(owner.kube('-n',NS,'get','pod','-l','job-name='+name,'-o','json'))['items']
        window.check(len(pods)<=1,'MULTIPLE_FIX_OWNER_PODS')
        if pods and pods[0]['status']['phase']=='Running':
            pod=pods[0]
            window.check(any(x.get('uid')==juid and x.get('kind')=='Job' for x in pod['metadata']['ownerReferences']),
                         'FIX_POD_OWNER_MISMATCH')
            child=('-n',NS,'exec',pod['metadata']['name'],'-c','owner','--')
            result=owner.kube(*child,'cat','/private/result',optional=True)
            if result is not None:
                break
        time.sleep(2)
    else:
        raise ValueError('FIX_OWNER_UNKNOWN_KEEP_JOB_AND_CHECK_EXACT_LEDGER')
    window.check(result.strip()==b'0','FIX_OWNER_STOP_KEEP_JOB_AND_JOURNAL')
    receipt=owner.kube(*child,'cat',f'/private/{args.step}.done.json')
    verify_done(json.loads(receipt),command,args,args.step)
    window.write(case/f'{args.step}.done.json',receipt)
    owner.kube(*child,'touch','/private/release')
    owner.cleanup('job',name,juid,op)
    owner.cleanup('secret',sname,suid,op)
    print('FIX_OWNER_NATIVE_STEP_COLLECTED '+args.step)


def verify_done(output, command, args, step):
    section='actors' if step in STEPS[:2] else 'grants'
    item=command[section][step]
    expected=output['expectedVersion']
    row_version=output['rowVersion']
    observed=output['observedRowVersion']
    window.check(set(output)=={'operationId','commandSha256','anchorSha256','step','rowId','expectedVersion',
                              'rowVersion','observedRowVersion','attempts','actors'}
                 and output['operationId']==command['operationId'] and output['step']==step
                 and output['commandSha256']==args.approved_plan_sha and output['anchorSha256']==args.anchor_sha256
                 and output['rowId']==item['rowId'] and type(expected) is int and expected>=item['version']
                 and type(row_version) is int and row_version==expected+1
                 and type(observed) is int and observed>=row_version
                 and type(output['attempts']) is int and 1<=output['attempts']<=4
                 and set(output['actors'])==set(STEPS[:2])
                 and (section=='grants' and observed==row_version and expected==item['version']
                      or section=='actors' and output['actors'][step]['version']==observed),
                 'FIX_OWNER_V2_NATIVE_COMMIT_RECEIPT_MISMATCH_KEEP_JOB')



def main():
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=('plan','render','execute'))
    p.add_argument('--case',type=Path,required=True)
    p.add_argument('--connection',type=Path)
    p.add_argument('--permit',type=Path)
    p.add_argument('--step',choices=STEPS)
    p.add_argument('--approved-plan-sha')
    p.add_argument('--confirm-operation')
    p.add_argument('--helper-sha256',required=True)
    p.add_argument('--anchor-sha256')
    a=p.parse_args()
    os.umask(0o077)
    window.private_dir(a.case)
    release=window.doc(HERE.parent/'sealed-owner-release.json')
    if a.mode=='plan':
        process=subprocess.run(plan_args(release,a.case,a.helper_sha256),capture_output=True,check=True,timeout=30)
        payload=json.loads(process.stdout)
        window.check((payload['updatedClients'],payload['updatedExistingGrants'],payload['newRows'])==(2,3,0)
                     and payload['ownerScopeContract']==CONTRACT and payload['maximumCasAttempts']==4,
                     'FIX_OWNER_SCOPE_PLAN_DRIFT')
        window.write(a.case/'native-fix-plan.json',payload)
        print('ACTUAL_SEALED_BOOT_FIX_PLAN_PASS sha256='+payload['sha256'])
        return
    window.check(a.connection and a.step and a.approved_plan_sha and a.confirm_operation and a.anchor_sha256,'EXACT_FIVE_STEP_OWNER_CASE_REQUIRED')
    plan_args(release,a.case,a.helper_sha256)
    done=a.case/f'{a.step}.done.json'
    if a.mode=='execute' and done.is_file():
        command=window.doc(a.case/'command.json')
        review=window.doc(a.case/'anchor-review.json')
        window.check(command['operationId']==a.confirm_operation
                     and window.digest(window.private(a.case/'command.json'))==a.approved_plan_sha
                     and window.digest(window.private(a.case/'version-anchor.json'))==a.anchor_sha256
                     and review['commandSha256']==a.approved_plan_sha and review['anchorSha256']==a.anchor_sha256,
                     'IMMUTABLE_COMMITTED_RECEIPT_INPUT_DRIFT')
        verify_done(window.doc(done),command,a,a.step)
        print('FIX_OWNER_V2_ALREADY_COMMITTED_READBACK '+a.step)
        return
    owner=driver()
    plan=window.doc(a.case/'native-fix-plan.json')
    job,secret,command=manifest(owner,release,a.case,a,plan)
    if a.mode=='render':
        window.write(a.case/f'{a.step}.job.json',job)
        window.write(a.case/f'{a.step}.inputs.json',secret)
        print('FIX_OWNER_LOCAL_RENDERED')
        return
    state,_,_=window.live_window('NATIVE_OWNER_FIX_SCOPES',a.permit,command['direction']=='ADD')
    execute(owner,a.case,a,state,release,job,secret,command)


if __name__=='__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        reason=str(exc)
        raise SystemExit(reason if re.fullmatch(r'[A-Z][A-Z0-9_]{3,95}',reason) else type(exc).__name__) from None
