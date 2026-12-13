#!/usr/bin/env python3
"""Campaign stages. The audit process is independent of the trace scorer."""
import json
import random
from pathlib import Path
import subprocess
import sys
import tempfile

from arena import BASE, build, evaluate, profile, run_case, vectors
from specimen.compile import truth
from teach import transfer

ROOT=BASE.parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from ihp_map import synth
from shrink_trace import minimize

CHIPS=('ledger','ribbon')


def prior(run,name):
    record=json.loads((run/'state.json').read_text())['stages'][name]
    if record['status']!='pass':
        raise ValueError('missing prerequisite '+name)
    return run/record['directory']


def control():
    # A specific loaded program. This establishes no lower bound on all Loom programs.
    p=dict(cuts=[3,8,16],rules=[[0,1,4,5]]*8)
    with tempfile.TemporaryDirectory() as tmp:
        compile_fn,exe=build('zero',tmp,sorted((BASE/'zero').glob('*.v')))
        result,_,_=run_case(compile_fn,exe,p,[1,4,9,63],[20]*4)
        def fails(events):
            widths,gaps=zip(*events)
            try:
                run_case(compile_fn,exe,p,widths,gaps)
            except AssertionError as err:
                if not str(err).startswith('tick '):
                    raise
                return True
            return False
        original=[(5,25)]*6+[(1,2),(1,3)]+[(9,25)]*4
        reduced=minimize(original,fails)
        if reduced!=[(1,2),(1,3)]:
            raise AssertionError(reduced)
        try:
            run_case(compile_fn,exe,p,[1,1],[2,3])
        except AssertionError as e:
            witness=str(e)
        if witness!='tick 18 expected 2 observed 0':
            raise AssertionError(witness)
        return dict(sparse=result,original=original,reduced=reduced,mismatch=witness)


def main(stage,run,out):
    def save(item):
        (out/'result.json').write_text(json.dumps(item,indent=2)+'\n')
    if stage=='map':
        maps={name:synth('candidate',[BASE/name/'candidate.v'],out/name,ROOT/'.aisl/ihp')
              for name in CHIPS}
        save(dict(maps=maps,icarus=subprocess.check_output(['iverilog','-V'],stderr=subprocess.DEVNULL,
                    text=True).splitlines()[0],python=sys.version))
    elif stage in ('rtl','cells'):
        matrix=list(vectors(20261213,36))
        matrix.append(('zero-regression',dict(cuts=[3,8,16],rules=[[0,1,4,5]]*8),[1,1],[2,3]))
        summary={}
        with (out/'pins.jsonl').open('w') as file:
            for name in CHIPS:
                src=None if stage=='rtl' else [prior(run,'map')/name/'cells.v']
                summary[name]=evaluate(name,matrix,file,src)
        save(summary)
    elif stage=='train':
        profiles=[('specimen',truth()),('ledger',profile(random.Random(12345))),
                  ('ribbon',profile(random.Random(21347)))]
        transfers=[]
        for teacher,p in profiles:
            for student in CHIPS:
                if student!=teacher:
                    transfers.append(transfer(teacher,student,p,914))
        save(dict(transfers=transfers,zero=control()))
    else:
        raise ValueError(stage)


if __name__=='__main__':
    main(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
