#!/usr/bin/env python3
"""Independent audit. Decode input edges and sum signed changes per output."""
import bisect
import hashlib
import json
from pathlib import Path
import sys


def require(ok,message):
    if not ok:
        raise ValueError(message)


def check_trace(row):
    data=bytes.fromhex(row['inputs'])
    observed=bytes.fromhex(row['levels'])
    require(len(observed)==len(data)==row['ticks'],'truncated trace')
    require(hashlib.sha256(observed).hexdigest()==row['pins_sha256'],'pin hash')
    p=row['profile']
    delta=[[0,0] for _ in data]
    state=width=0
    widths=[]
    for t,value in enumerate(data):
        if value&1:
            width+=1
        elif width:
            widths.append(width)
            index=bisect.bisect_left(p['cuts'],width)+state*4
            state,mask,duration_offset,span=p['rules'][index]
            for lane in range(2):
                if mask & (1<<lane):
                    delta[t+duration_offset][lane]+=1
                    delta[t+duration_offset+span][lane]-=1
            width=0
    require(widths==row['widths'],'pulse extraction')
    levels=bytes([0]*8)
    levels+=b''.join(bytes([1])*w+bytes(g) for w,g in zip(widths,row['gaps']))+bytes(66)
    require(bytes(v&1 for v in data)==levels,'gap extraction')
    lo=hi=0
    for t,(a,b) in enumerate(delta):
        lo+=a
        hi+=b
        expected=2*(lo>0)+4*(hi>0)
        require(observed[t]==expected,(row['case'],t,expected,observed[t]))
    return sum(widths),len(widths)


def equivalent(left,right):
    pairs={(0,0)}
    visited=set()
    while pairs:
        a,b=pairs.pop()
        visited.add((a,b))
        for width in range(1,64):
            def row(machine,state):
                return machine['rules'][state*4+bisect.bisect_left(machine['cuts'],width)]
            l,r=row(left,a),row(right,b)
            require(l[1:]==r[1:],'inequivalent inferred transition')
            successor=(l[0],r[0])
            if successor not in visited:
                pairs.add(successor)
    return len(visited)


def audit(run):
    state=json.loads((run/'state.json').read_text())['stages']
    def file(stage,name='result.json'):
        require(state[stage]['status']=='pass',stage)
        return run/state[stage]['directory']/name
    trace_sets=[]
    for stage in ('rtl','cells'):
        for chip in ('ribbon','ledger'):
            records={}
            with file(stage,'pins.jsonl').open() as f:
                for line in f:
                    item=json.loads(line)
                    if item['candidate']!=chip:
                        continue
                    check_trace(item)
                    name=item['case']
                    require(name not in records,'duplicate '+name)
                    records[name]={k:item[k] for k in ['profile','inputs','levels','ticks','widths','gaps']}
            require(len(records)==48,'case count')
            require(all('random-'+str(i) in records for i in range(36)),'random coverage')
            require('zero-regression' in records,'no baseline contrast')
            trace_sets.append(records)
    require(all(r==trace_sets[0] for r in trace_sets),'different corpus or pins')
    cases=trace_sets[0]
    learned=json.loads(file('train').read_text())
    transfers=learned['transfers']
    require({(x['teacher'],x['student']) for x in transfers}==
            {('specimen','ledger'),('specimen','ribbon'),('ledger','ribbon'),('ribbon','ledger')},'missing transfer')
    for x in transfers:
        require(0<x['queries']<=371,'probe budget')
        equivalent(x['truth'],x['inferred'])
    require(transfers[0]['pins_sha256']==transfers[1]['pins_sha256'],'specimen disagreement')
    maps=json.loads(file('map').read_text())['maps']
    return dict(status='pass',cases=len(cases),samples_per_design_per_backend=sum(r['ticks'] for r in cases.values()),
                pulses_per_design_per_backend=sum(len(r['widths']) for r in cases.values()),
                area_um2={name:item['area_um2'] for name,item in maps.items()},
                zero=learned['zero'],transfers=transfers,
                trace_digest=hashlib.sha256(json.dumps(cases,sort_keys=True).encode()).hexdigest())


if __name__=='__main__':
    result=audit(Path(sys.argv[1]))
    (Path(sys.argv[2])/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['status'],result['trace_digest'])
