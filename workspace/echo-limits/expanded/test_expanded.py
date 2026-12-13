#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compiler contract and independent cycle comparison via the frozen pin bench."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
commands = runpy.run_path(str(HERE / "compiler.py"))["commands"]


def ring(states):
    # Visit every state in order. All widths in 1..63 are noncontiguous
    # repeats, with the same symbols spread over different table indices.
    def entry(s, k):
        return [(s+1) % states, 1+(s+k) % 3, 4+(s*7+k*3) % 28, 1+(s*5+k*3) % 31]

    return [[entry(s, w % 8) for w in range(1, 64)] for s in range(states)]


def waveform(rows, pairs):
    stimulus = [0]*12
    state = 0
    intervals = []
    for width, gap in pairs:
        stimulus += [1]*width
        state, mask, delay, duration = rows[state][width-1]
        first = len(stimulus) + delay
        intervals.append((first, first+duration, mask))
        stimulus += [0]*gap
    stimulus += [0]*66
    # Per-lane reference counts. Two overlapping replies to one pin end
    # separately and their union must remain asserted up to the later end.
    events = [[0, 0] for _ in stimulus]
    for first, end, mask in intervals:
        for lane in (0, 1):
            if mask & (1 << lane):
                events[first][lane] += 1
                events[end][lane] -= 1
    data = bytearray()
    a = b = 0
    for da, db in events:
        a += da
        b += db
        data.extend([6, 2*(a > 0) + 4*(b > 0)])
    image = commands(rows)
    inputs = [v | (i*42 & 254) for i, v in enumerate(stimulus)]
    raw = " ".join(map(str, [len(image), *image, len(inputs), *inputs]))
    return raw + "\n", data


class Expanded(unittest.TestCase):
    def test_invalid(self):
        for rows in (None, [], ring(9), [[]], [ring(1)[0][:-1]], [ring(1)[0]+[[0,1,4,1]]]):
            with self.assertRaises(ValueError):
                commands(rows)
        for bad in (None, [0], [0,1,4,1,0], [False,1,4,1], [1,1,4,1],
                    [-1,1,4,1], [0,0,4,1], [0,4,4,1], [0,1,3,1], [0,1,32,1],
                    [0,1,4,0], [0,1,4,32], [0,1,4,1.0]):
            rows = ring(1)
            rows[0][62] = bad
            with self.assertRaises(ValueError):
                commands(rows)

    def test_shared_columns(self):
        rows = [[[1,1,4,1]]*63, [[0,1,4,1]]*63]
        self.assertEqual(len(commands(rows)), 194)
        # Only the last state varies. Eight distinct response columns
        # fit, but the ninth must fail even though state 0 is constant.
        for w in range(8):
            rows[1][w] = [0, 1, 4+w, 1]
        encoded = commands(rows)
        self.assertTrue(all(64 <= v < 128 for v in encoded[1:-1]))
        rows[1][-1] = [1, 1, 4, 1]
        with self.assertRaisesRegex(ValueError, "eight"):
            commands(rows)

    def test_icarus(self):
        traces = []
        for n in range(1, 9):
            # Every (state,width) pair once in isolation.
            pairs = [(w, 64) for w in range(1,64) for _ in range(n)]
            # Repeat identical requests densely, then force deadlines to invert.
            pairs += [(1, 2)]*31 + [(w, 2) for w in range(1, 9)]*6
            traces.append(waveform(ring(n), pairs))
        # Catch a classifier that merges symbols using only state zero.
        rows = [[[1, 1, 4, 1]]*63, [[0, 2, 31, 31]]*63]
        rows[1][62] = [1, 3, 4, 1]
        traces.append(waveform(rows, [(1,2), (63,2), (1,2), (1,2), (1,2)]))
        (HERE/"build").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=HERE/"build") as work:
            exe = Path(work)/"sim"
            tb = HERE.parents[1]/"protocol-forge/tb.sv"
            subprocess.run(["iverilog", "-g2012", "-s", "tb", "-o", str(exe),
                            str(tb), str(HERE/"candidate.v")], check=True, timeout=30)
            result = subprocess.run(["vvp", str(exe)], input="".join(x[0] for x in traces),
                                    text=True, capture_output=True, check=True, timeout=60)
        self.assertEqual(result.stderr, "")
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), len(traces))
        for line, (_, want) in zip(lines, traces):
            prefix, latency, trace = line.split()
            self.assertEqual(prefix, "TRACE")
            self.assertEqual(int(latency), 582)
            got = bytes.fromhex(trace)
            self.assertEqual(len(got), len(want))
            if got != want:
                i = next(j for j, (x, y) in enumerate(zip(got, want)) if x != y)
                self.fail(f"sample {i//2}, byte {i%2}, expected {want[i]}, saw {got[i]}")
        print(len(lines), "loads,", sum(len(x[1])//2 for x in traces), "samples")


if __name__ == "__main__":
    unittest.main()
