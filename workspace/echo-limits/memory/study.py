#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Audit the held-out cases against frozen Echo and cross-check the RTL twin."""

import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
from random import Random
import subprocess
import tempfile

from devices import DEVICES, RTL_CASE, cases

HERE = Path(__file__).resolve().parent
BLOB = "b31ac9984f275ce9e78f2ae002983ae9719adccc:tools/learn.py"
EXPECTED = "0209dc675c1f0763d327109ab7703325bd1928643e7f624a4dc42e9ded4e8126"


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def v1(path):
    code = subprocess.check_output(["git", "-C", str(path), "show", BLOB])
    require(hashlib.sha256(code).hexdigest() == EXPECTED, "wrong Echo source")
    ns = {}
    exec(compile(code, BLOB, "exec"), ns)
    return ns["learn_pins"]


def word(pairs):
    inputs = [0] * 12
    for width, gap in pairs:
        require(1 <= width <= 63 and gap >= 2, (width, gap))
        inputs.extend([1] * width + [0] * gap)
    return inputs + [0] * 66


def predict(table, samples):
    # Decode runs and draw half-open intervals rather than keeping deadlines.
    out = bytearray(len(samples))
    state, start = 0, None
    for tick, high in enumerate(samples):
        if high and start is None:
            start = tick
        elif not high and start is not None:
            index = sum(start + c < tick for c in table["cuts"])
            state, mask, delay, length = table["rules"][state*4 + index]
            for t in range(tick+delay, min(tick+delay+length, len(samples))):
                out[t] |= mask << 1
            start = None
    return bytes(out)


def state_count(step):
    # Reachability followed by finite-state partition refinement.
    rows = {}
    todo = [0]
    while todo:
        state = todo.pop()
        if state in rows:
            continue
        rows[state] = [step(state, width) for width in range(1, 64)]
        for successor, mask, delay, length in rows[state]:
            require(1 <= mask <= 3 and 4 <= delay <= 31 and 1 <= length <= 31,
                    "timing outside contract")
            if successor not in rows:
                todo.append(successor)
    label = dict.fromkeys(rows, 0)
    while True:
        seen, new = {}, {}
        for state in rows:
            key = tuple((label[dest], m, d, n) for dest, m, d, n in rows[state])
            new[state] = seen.setdefault(key, len(seen))
        if label == new:
            return len(seen)
        label = new


def first_difference(step, table):
    # Breadth-first search over exact products in the settled alphabet.
    todo = deque([(0, 0, ())])
    seen = set()
    while todo:
        i, j, prefix = todo.popleft()
        if (i, j) in seen:
            continue
        seen.add((i, j))
        for width in range(1, 64):
            a, *wanted = step(i, width)
            symbol = sum(c < width for c in table["cuts"])
            b, *got = table["rules"][4*j+symbol]
            if wanted != got:
                return prefix + (width,)
            todo.append((a, b, prefix + (width,)))
    return None


def rtl_replay(probe, probes):
    rng = Random(420310)
    probes = list(probes)
    for _ in range(64):
        probes.append(word([(rng.choice([1, 1, 22, 23, 63, rng.randint(1, 63)]),
                             rng.randint(2, 10)) for i in range(30)]))
    # Immediately reset with pending outputs still in the pipe.
    probes += [[1, 0, 0], [0] * 20, [1] * 23 + [0] * 6, [0] * 21]
    stream = "".join("".join(str(b) for b in s) + "\n" for s in probes)
    with tempfile.TemporaryDirectory() as tmp:
        sim = Path(tmp) / "sim"
        subprocess.run(["iverilog", "-g2012", "-s", "tb", "-o", str(sim),
                        str(HERE / "adversary.v"), str(HERE / "tb.sv")], check=True, timeout=30)
        got = subprocess.check_output(["vvp", str(sim)], input=stream,
                                      text=True, timeout=30).splitlines()
    require(len(got) == len(probes), "wrong simulation length")
    for i, (samples, line) in enumerate(zip(probes, got)):
        require(bytes.fromhex(line) == probe(samples), f"RTL disagreement query {i}")
    return {"queries": len(probes), "ticks": sum(map(len, probes))}


def audit(learn):
    report = {}
    for name, device, witness in cases():
        probes = []

        def instrument(samples):
            probes.append(list(samples))
            return device(samples)

        step = DEVICES[name][0]
        result = {"observable_states": state_count(step)}
        try:
            table = learn(instrument)
        except ValueError as exc:
            result.update(rejected=str(exc))
        else:
            for samples in probes:
                require(device(samples) == predict(table, samples), "training mismatch")
            shortest = first_difference(step, table)
            require(shortest is not None, "equivalent to baseline")
            samples = word(witness)
            wanted, got = device(samples), predict(table, samples)
            require(wanted != got, "bad held-out trace")
            require(len(shortest) == len(witness), "witness longer than necessary")
            bad = next(i for i, (x, y) in enumerate(zip(wanted, got)) if x != y)
            result.update(first_wrong_tick=bad, expected=wanted[bad], predicted=got[bad],
                          shortest_length=len(shortest))
        samples = word(witness)
        require(samples[:-66] not in probes, "witness in baseline training")
        reference = device(samples)
        require(type(reference) is bytes and len(reference) == len(samples), name)
        require(set(reference).issubset({0, 2, 4, 6}), name)
        # Truncating a probe at any tick cannot change any earlier response.
        for t in range(len(samples)):
            require(device(samples[:t]) == reference[:t], f"{name} prefix {t}")
        if name == RTL_CASE:
            result["rtl"] = rtl_replay(device, probes + [samples])
        result.update(queries=len(probes), ticks=sum(map(len, probes)))
        report[name] = result
    require(sum("rejected" in r for r in report.values()) == 2, "changed rejection count")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("loom", type=Path, help="local tt-loom checkout containing b31ac99")
    args = parser.parse_args()
    print(json.dumps(audit(v1(args.loom)), indent=2, sort_keys=True))
