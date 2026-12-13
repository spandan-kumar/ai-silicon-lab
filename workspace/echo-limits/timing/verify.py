#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independent v1 negative controls and Python/RTL differential check."""
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random
import runpy
import subprocess
import sys
import tempfile

from devices import RTL_CASE, cases

ROOT = Path(__file__).resolve().parent
FROZEN = "0209dc675c1f0763d327109ab7703325bd1928643e7f624a4dc42e9ded4e8126"


def samples(word):
    trace = [0] * 12
    for w, gap in word:
        trace += [1] * w + [0] * gap
    return trace + [0] * 66


def predict(table, word):
    # Build a set of active sample indices for each separate output pin.
    indices = [set(), set()]
    state = 0
    t = 12
    for w, gap in word:
        t += w
        c = sum(w > cut for cut in table["cuts"])
        state, mask, delay, duration = table["rules"][state*4+c]
        for k in (0, 1):
            if mask & (1 << k):
                indices[k].update(range(t+delay, t+delay+duration))
        t += gap
    return bytes(2*(i in indices[0]) + 4*(i in indices[1]) for i in range(t+66))


def verify_rtl(probe):
    # All pairs across threshold edges and a spread of gaps, then stateful
    # dense bursts. A fixed seed makes each trace reproducible.
    rng = Random(8419)
    stimuli = [samples([(x, g), (y, 2)]) for x, g, y in product(
        (1, 24, 25, 63), (2, 3, 26, 27, 29, 64), range(1, 64))]
    for _ in range(40):
        stimuli.append(samples([(rng.choice((1, 25, 24, 26, 2)), rng.randint(2, 6))
                                for _ in range(100)]))
    raw = "".join(" ".join(map(str, [len(s), *s])) + "\n" for s in stimuli)
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "sim"
        subprocess.run(["iverilog", "-g2012", "-s", "tb", "-o", str(exe),
                        str(ROOT/"adversary.v"), str(ROOT/"tb.v")], check=True, timeout=20)
        p = subprocess.run(["vvp", str(exe)], input=raw, capture_output=True,
                           text=True, check=True, timeout=30)
    lines = p.stdout.splitlines()
    if p.stderr or len(lines) != len(stimuli):
        raise AssertionError((p.stderr, len(lines)))
    for i, (s, line) in enumerate(zip(stimuli, lines)):
        if bytes.fromhex(line) != probe(s):
            raise AssertionError(f"RTL mismatch, trace {i}")
    print(f"RTL {len(lines)} traces, {sum(map(len, stimuli))} samples")


def check(source):
    if sha256(source.read_bytes()).hexdigest() != FROZEN:
        raise ValueError("use b31ac99:tools/learn.py")
    learn = runpy.run_path(str(source))["learn_pins"]
    names = set()
    for name, probe, word in cases():
        if name in names or not word:
            raise AssertionError(name)
        names.add(name)
        trace = samples(word)
        got = probe(trace.copy())
        if not isinstance(got, bytes) or len(got) != len(trace) or set(got) - {0, 2, 4, 6}:
            raise AssertionError(name)
        # Repeated calls must reset. A truncated input cannot alter its prefix.
        for i in range(len(trace)+1):
            if probe(trace[:i]) != got[:i]:
                raise AssertionError((name, i))
        try:
            profile = learn(probe)
        except ValueError as e:
            if name != "timing-doublet" or "multiple levels" not in str(e):
                raise
            print(name, "rejected", str(e))
            continue
        pred = predict(profile, word)
        if pred == got:
            raise AssertionError(f"{name} lacks a witness")
        mismatch = next(i for i in range(len(got)) if got[i] != pred[i])
        print(name, "accepted", mismatch, "predicted", pred[mismatch], "actual", got[mismatch])
        if name == RTL_CASE:
            verify_rtl(probe)
    if RTL_CASE not in names or len(names) != 10:
        raise AssertionError("incomplete challenge set")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
