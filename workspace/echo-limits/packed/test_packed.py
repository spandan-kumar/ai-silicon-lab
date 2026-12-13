#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run compact RTL on inferred tables if supplied, plus standalone controls."""
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
commands = runpy.run_path(str(HERE/"compiler.py"))["commands"]


def ring():
    # Each of eight length-eight rows shares slots with its neighbours.
    # All 16 transitions appear. A successful placement has to wrap.
    cells = [[i % 8, 1+i//8, 4+i, 1+2*i] for i in range(16)]
    classes = [((w-1)//8+1) % 8 for w in range(1, 64)]
    return [[cells[(2*s+c) % 16] for c in classes] for s in range(8)]


def controls():
    yield "overlap", ring()
    yield "odd", [[[w%2, 1+s, 4+w%2, 1+s] for w in range(1,64)] for s in range(2)]
    yield "spot", [[[0, 2, 4 if w == 25 else 31, 31] for w in range(1,64)]]
    yield "mixed", [[[0, 1, 4 if w == 9 else (6 if w < 20 else 10), 2] for w in range(1,64)]]


def load(path):
    for name, item in sorted(json.loads(path.read_text()).items()):
        if name.startswith("memory-") and item["extended"]["status"] == "finite-pass":
            yield name, item["extended"]["rows"]


def check_capacity():
    # Each row requires six consecutive slots and forbids sharing between
    # rows. Having just six distinct transitions does not guarantee a fit.
    blocked = [[[s, 1, 4+min((w-1)//11,5)%2, 1] for w in range(1,64)] for s in range(3)]
    too_many = [[[s, 1, 4+min((w-1)//10,6), 1] for w in range(1,64)] for s in range(3)]
    invalid = [None, [], [None], [[None]*63], [[[0, 0, 4, 1]]*63],
               [[[1, 1, 4, 1]]*63], [[[0, 1, 4, 32]]*63], [[[0, 1, 4, True]]*63],
               [[[0, 1, w%10+4, 1] for w in range(63)]], too_many, blocked]
    for rows in invalid:
        try:
            commands(rows)
        except ValueError:
            continue
        raise AssertionError(f"invalid table accepted {rows!r}")
    print(len(invalid), "rejections")


def trace(rows):
    # Construct a word to visit each reachable (state,width) pair, even
    # when some states have no outgoing path to the others. For isolated
    # transitions, reset by starting a fresh trace per access prefix.
    access = {0: []}
    todo = [0]
    while todo:
        s = todo.pop()
        for width, (nxt, *_) in enumerate(rows[s], 1):
            if nxt not in access:
                access[nxt] = access[s] + [width]
                todo.append(nxt)
    for prefix in access.values():
        for w in range(1,64):
            yield [(x, 64) for x in prefix+[w]]
    yield [(w, 2) for w in [1,2,3,4,9,25,57,1,1,1,17,43,63]*12]


def encode(rows, pairs):
    stimulus = [0]*12
    s = 0
    events = []
    for width, gap in pairs:
        stimulus += [1]*width
        s, mask, delay, duration = rows[s][width-1]
        events.append((len(stimulus)+delay, duration, mask))
        stimulus += [0]*gap
    stimulus += [0]*66
    want = bytearray(len(stimulus))
    for first, duration, mask in events:
        for i in range(first, first+duration):
            want[i] |= mask << 1
    config = commands(rows)
    raw = " ".join(map(str, [len(config), *config, len(stimulus), *stimulus])) + "\n"
    return raw, want


def run(subjects):
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/"sim"
        tb = HERE.parents[1]/"protocol-forge/tb.sv"
        subprocess.run(["iverilog","-g2012","-s","tb","-o",str(exe),str(tb),
                        str(HERE/"candidate.v")], check=True, timeout=30)
        for name, rows in subjects:
            tests = [encode(rows, pairs) for pairs in trace(rows)]
            response = subprocess.run(["vvp",str(exe)], text=True,
                                      input="".join(t[0] for t in tests),
                                      capture_output=True, check=True, timeout=60)
            lines = response.stdout.splitlines()
            if response.stderr or len(lines) != len(tests):
                raise AssertionError((name, response.stderr, len(lines)))
            for i, (line, (_, want)) in enumerate(zip(lines, tests)):
                tag, latency, trace_hex = line.split()
                got = bytes.fromhex(trace_hex)
                if (tag, latency) != ("TRACE", "168") or got[::2] != bytes([6])*len(want):
                    raise AssertionError((name, i, "header, size or OE"))
                if got[1::2] != want:
                    raise AssertionError((name, i, "waveform mismatch"))
            print(name, len(tests), "loads", sum(len(t[1]) for t in tests), "samples", flush=True)


if __name__ == "__main__":
    check_capacity()
    cases = list(controls())
    if len(sys.argv) > 1:
        inferred = list(load(Path(sys.argv[1])))
        if not inferred:
            raise SystemExit("no inferred memory tables in supplied input")
        cases.extend(inferred)
    run(cases)
