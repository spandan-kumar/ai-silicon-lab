#!/usr/bin/env python3
"""Keep peer checks separate from the primary oracle. Retain actual exits."""
import json
from pathlib import Path
import subprocess
import sys
import time
import hashlib

base=Path(__file__).resolve().parent
checks=[
    ('ledger',['verilator','--lint-only','-Wall','candidate.v']),
    ('ribbon',['verilator','--lint-only','-Wall','candidate.v']),
    ('ribbon',['yosys','span.ys']),
    ('ledger',[sys.executable,'interval_check.py']),
    ('ledger',[sys.executable,'peer_check.py']),
    ('ribbon',[sys.executable,'peer.py']),
    ('ribbon',[sys.executable,'sweep.py']),
    ('learner',[sys.executable,'-m','unittest','-v']),
    ('learner',[sys.executable,'stress.py']),
    ('learner',[sys.executable,'stress.py']),
]
if __name__=='__main__':
    output=Path(sys.argv[1])/'result.json'
    results=[]
    for cwd,argv in checks:
        start=time.monotonic()
        run=subprocess.run(argv,cwd=base/cwd,timeout=100,capture_output=True)
        print(cwd,argv,run.returncode,flush=True)
        sys.stdout.buffer.write(run.stdout)
        sys.stderr.buffer.write(run.stderr)
        results.append(dict(cwd=cwd,command=argv,exit_code=run.returncode,seconds=time.monotonic()-start,
                            stdout_sha256=hashlib.sha256(run.stdout).hexdigest()))
        output.write_text(json.dumps(results,indent=2)+'\n')
        run.check_returncode()
    if results[-1]['stdout_sha256']!=results[-2]['stdout_sha256']:
        raise RuntimeError('unstable cross-architecture replay')
