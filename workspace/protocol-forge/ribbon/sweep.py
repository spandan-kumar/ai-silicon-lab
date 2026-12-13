#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exhaust all legal intervals and output masks as isolated pulses."""
from itertools import product
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import arena


def check():
    # Choose widths so the row visits are 0,1,2,3,4,5,6,7 in order.
    # Independently concatenate flat waveforms, no interval union oracle.
    combos = list(product(range(1, 4), range(4, 32), range(1, 32)))
    patterns, references = [], []
    with tempfile.TemporaryDirectory() as tmp:
        compiler, exe = arena.build("ribbon", tmp)
        for base in range(0, len(combos), 8):
            rules, s, want = [], bytearray(), bytearray()
            for i in range(8):
                mask, delay, duration = combos[(base+i) % len(combos)]
                width = (i % 4) + 1
                rules.append([int(3 <= i <= 6), mask, delay, duration])
                s.extend(bytes([1])*width + bytes(64))
                want.extend(bytes(width+delay) + bytes([mask*2])*duration +
                            bytes(64-delay-duration))
            words = compiler({"cuts": [1, 2, 3], "rules": rules})
            patterns.append(arena.command_line(words, s))
            references.append(want)
        result = subprocess.run(["vvp", str(exe)], input="".join(patterns),
                                capture_output=True, text=True, check=True, timeout=60)
    lines = result.stdout.splitlines()
    if result.stderr or len(lines) != len(patterns):
        raise AssertionError((result.stderr, len(lines), len(patterns)))
    for case, (line, want) in enumerate(zip(lines, references)):
        _, got = arena.decode(line, len(want))
        if got != want:
            tick = next(i for i, (a, b) in enumerate(zip(want, got)) if a != b)
            raise AssertionError((case, tick, want[tick], got[tick]))
    print(f"{len(combos)} unique (mask,delay,duration) triples, "
          f"{len(patterns)} loads, {sum(map(len,references))} checked samples")


if __name__ == "__main__":
    check()
