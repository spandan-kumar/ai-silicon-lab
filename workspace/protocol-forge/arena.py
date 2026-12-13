#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Black-box pin simulation. No internal DUT reads or candidate-reported results."""
from pathlib import Path
import argparse
import hashlib
import json
import random
import runpy
import subprocess
import tempfile
import time

BASE = Path(__file__).resolve().parent


def profile(rng):
    return {"cuts": sorted(rng.sample(range(1,63),3)),
            "rules": [[rng.randrange(2),rng.randint(1,3),rng.randint(4,31),rng.randint(1,31)]
                      for i in range(8)]}


def validate(p):
    cuts, rules = p['cuts'], p['rules']
    if len(cuts)!=3 or sorted(set(cuts))!=cuts or not all(type(c) is int and 1<=c<=62 for c in cuts):
        raise ValueError("bad cuts")
    bounds = [(0,1),(1,3),(4,31),(1,31)]
    if len(rules)!=8 or any(len(row)!=4 or any(type(x) is not int or not a<=x<=b
            for x,(a,b) in zip(row,bounds)) for row in rules):
        raise ValueError("bad table")


def vectors(seed, count, peer=True):
    rng = random.Random(seed)
    for i in range(count):
        p = profile(rng)
        widths = list(range(1,64))
        rng.shuffle(widths)
        widths += [rng.choice([1,2,3]) for _ in range(45)]
        yield f"random-{i}",p,widths,[rng.choice([2,2,3,10,63,65]) for _ in widths]
    if peer:
        for path in sorted((BASE/'attacks').glob('*.py')) + [BASE/'learner/challenges.py']:
            for name,p,w,g in runpy.run_path(str(path))['cases']():
                yield path.stem+'-'+name,p,list(w),list(g)


def stimulus(widths,gaps):
    if len(widths)!=len(gaps) or not widths:
        raise ValueError("missing pulse or gap")
    s = bytearray(8)
    falls = []
    for w,g in zip(widths,gaps):
        if not (1<=w<=63 and g>=2):
            raise ValueError((w,g))
        s.extend([1]*w)
        falls.append(len(s))
        s.extend([0]*g)
    s.extend([0]*66)
    return bytes(level | ((t*114)&254) for t,level in enumerate(s)), falls


def expected(p,widths,falls,size):
    validate(p)
    state = 0
    out = bytearray(size)
    for w,f in zip(widths,falls):
        i = 4*state + sum(w>c for c in p['cuts'])
        state,mask,delay,duration = p['rules'][i]
        for t in range(f+delay, f+delay+duration):
            out[t] |= mask<<1
    return bytes(out)


def command_line(b, s):
    if not b or any(type(v) is not int or v not in range(128) for v in b):
        raise ValueError("invalid host commands")
    return ' '.join(map(str,[len(b),*b,len(s),*s]))+'\n'


def decode(line,size):
    prefix,latency,levels=line.split()
    if prefix!='TRACE' or len(levels)!=4*size:
        raise ValueError(f"missing samples {line[:40]}")
    raw=bytes.fromhex(levels)
    if raw[::2]!=bytes([6])*size:
        raise ValueError(f"wrong OE at tick {next(i for i,x in enumerate(raw[::2]) if x!=6)}")
    return int(latency),raw[1::2]


def build(name,work,source=None):
    path = BASE/name
    compile_fn = runpy.run_path(str(path/'compile.py'))['commands']
    exe = Path(work)/'sim'
    args = ['iverilog','-DFUNCTIONAL','-DSIM','-g2012','-s','tb','-o',str(exe),str(BASE/'tb.sv')]
    args += [str(f) for f in (source or [path/'candidate.v'])]
    subprocess.run(args, check=True,timeout=60)
    return compile_fn,exe


def run_case(compiler,exe,p,widths,gaps,program=None):
    s,falls=stimulus(widths,gaps)
    want=expected(p,widths,falls,len(s))
    config=list(compiler(program or p))
    start=time.monotonic()
    run=subprocess.run(['vvp',str(exe)],input=command_line(config,s),text=True,
                       capture_output=True,timeout=20)
    seconds=time.monotonic()-start
    if run.returncode or run.stderr:
        raise RuntimeError((run.returncode,run.stderr,run.stdout[-300:]))
    cycles,got=decode(run.stdout,len(s))
    if got!=want:
        i=next(i for i,(a,b) in enumerate(zip(got,want)) if a!=b)
        raise AssertionError(f"tick {i} expected {want[i]} observed {got[i]}")
    return dict(commands=len(config),load_cycles=cycles,ticks=len(s),
                pins_sha256=hashlib.sha256(got).hexdigest(),simulation_seconds=seconds),s,got


def evaluate(name,cases,save=None,source=None):
    results={}
    with tempfile.TemporaryDirectory() as work:
        start=time.monotonic()
        compiler,exe=build(name,work,source)
        elapsed=time.monotonic()-start
        for label,p,widths,gaps in cases:
            if label in results:
                raise ValueError("duplicate case name")
            try:
                result,s,got=run_case(compiler,exe,p,widths,gaps)
            except Exception:
                print("FAIL",name,label,json.dumps([p,widths,gaps]),flush=True)
                raise
            results[label]=result
            if save:
                save.write(json.dumps(dict(candidate=name,case=label,profile=p,widths=widths,
                     gaps=gaps,inputs=s.hex(),levels=got.hex(),**result))+'\n')
    print(name,len(results),"cases",sum(r['ticks'] for r in results.values()),"samples")
    return dict(build_seconds=elapsed,cases=results)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('name',nargs='+')
    parser.add_argument('--count',type=int,default=8)
    parser.add_argument('--seed',type=int,default=413)
    parser.add_argument('--no-peer',action='store_true')
    a=parser.parse_args()
    corpus=list(vectors(a.seed,a.count,not a.no_peer))
    if not corpus:
        parser.error("empty corpus")
    for name in a.name:
        evaluate(name,corpus)
