#!/usr/bin/env python3
"""Publish compact differential evidence and validate it without EDA tools."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from audit import audit, require

ROOT=Path(__file__).resolve().parents[2]
EXP=ROOT/'experiments/protocol-forge'
sys.path.insert(0,str(ROOT/'tools'))
from experiment_registry import load_json, sha256_file

FILES={'rtl':['pins.jsonl'],'cells':['pins.jsonl'],'map':['result.json'],
       'train':['result.json'],'attacks':['result.json'],'audit':['result.json']}


def publish(run,out):
    subprocess.run([str(EXP/'run'),'status',run.name],cwd=ROOT,check=True)
    state=load_json(run/'state.json')
    require(state['status']=='verified','run has no verified seal')
    out.mkdir(exist_ok=True)
    receipts={}
    for stage,files in FILES.items():
        directory=run/state['stages'][stage]['directory']
        receipts[stage]=load_json(directory/'receipt.json')
        for filename in files:
            data=(directory/filename).read_bytes()
            if filename.endswith('jsonl'):
                data=gzip.compress(data,mtime=0)
                filename+='.gz'
            (out/(stage+'-'+filename)).write_bytes(data)
    (out/'receipts.json').write_text(json.dumps(receipts,indent=2)+'\n')
    (out/'identity.json').write_text(json.dumps(state['identity'],indent=2)+'\n')


def verify(out):
    recipe=load_json(EXP/'recipe.json')
    ident=load_json(out/'identity.json')
    for key,path in [('recipe',EXP/'recipe.json'),('runner',ROOT/'tools/campaign.py'),
                     ('prior_art',EXP/'prior.json'),('record',EXP/'records/attempt.json')]:
        require(sha256_file(path)==ident[key+'_sha256'],key+' changed')
    require({e['path']:e['sha256'] for e in recipe['inputs']}==ident['inputs'],'pin list differs')
    for path,digest in ident['inputs'].items():
        require(sha256_file(ROOT/path)==digest,'changed '+path)
    receipts=load_json(out/'receipts.json')
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        state={'stages':{}}
        for stage,files in FILES.items():
            receipt=receipts[stage]
            require(receipt['exit_code']==0 and receipt['status']=='pass',stage)
            (root/stage).mkdir()
            state['stages'][stage]=dict(status='pass',directory=stage)
            for filename in files:
                path=out/(stage+'-'+filename)
                if filename.endswith('jsonl'):
                    data=gzip.decompress(Path(str(path)+'.gz').read_bytes())
                else:
                    data=path.read_bytes()
                require(hashlib.sha256(data).hexdigest()==receipt['sha256'][filename],
                        'changed '+str(path))
                (root/stage/filename).write_bytes(data)
        (root/'state.json').write_text(json.dumps(state))
        report=audit(root)
        require(report==load_json(root/'audit/result.json'),'report disagrees with recomputation')
        checks=load_json(root/'attacks/result.json')
        require(len(checks)==10 and all(c['exit_code']==0 for c in checks),'peer checks missing')
        require(checks[-1]['stdout_sha256']==checks[-2]['stdout_sha256'],'unstable replay')
        print(f"Verified {report['cases']} cases across four traces per case. {report['trace_digest']}")


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--publish',help='verified run basename under runs/')
    cli.add_argument('--evidence',type=Path,default=EXP/'evidence')
    args=cli.parse_args()
    if args.publish:
        publish(ROOT/'runs'/args.publish,args.evidence)
    verify(args.evidence)
