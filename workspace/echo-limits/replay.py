"""Program both candidates from sealed hypotheses and retain complete pin traces."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from discover import HERE, FORGE
from score import devices, vectors, guard
from expanded import compiler as expanded
from packed import compiler as packed
sys.path.insert(0,str(FORGE))
from arena import command_line, decode
from ihp_map import synth

CHIPS = {"packed": packed, "expanded": expanded}


def compile_cases(records, chip):
    for name, _, witness, _ in devices():
        item = records[name]["refined"]
        if item["status"] != "finite-pass":
            continue
        try:
            commands = CHIPS[chip].commands(item["rows"])
        except ValueError as exc:
            yield name, str(exc), []
            continue
        yield name, commands, [guard.samples(word) for word in vectors(name, witness)]


def simulate(records, chip, source):
    data = {}
    lines, labels = [], []
    for name, program, words in compile_cases(records, chip):
        if not words:
            data[name] = dict(refused=program)
            continue
        data[name] = dict(commands=program, traces=[])
        for bits in words:
            lines.append(command_line(program, bits))
            labels.append((name, len(bits)))
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/"sim"
        subprocess.run(["iverilog","-DFUNCTIONAL","-DSIM","-g2012","-s","tb","-o",str(exe),
                        str(FORGE/"tb.sv"), str(source)], check=True, timeout=90)
        result = subprocess.run(["vvp",str(exe)], input="".join(lines), text=True,
                                capture_output=True, check=True, timeout=360)
    output = result.stdout.splitlines()
    if result.stderr or len(output) != len(labels):
        raise ValueError((result.stderr, len(output)))
    for line, (name, size) in zip(output, labels):
        latency, observed = decode(line, size)
        if latency != len(data[name]["commands"])*3:
            raise ValueError("incorrect load latency")
        data[name]["traces"].append(dict(ticks=latency, output=observed.hex()))
    return data


def prior(run, name):
    stage = json.loads((run/"state.json").read_text())["stages"][name]
    if stage["status"] != "pass":
        raise ValueError(name)
    return run/stage["directory"]


def read(run, name):
    return json.loads((prior(run,name)/"result.json").read_text())


def stage(name, run, out):
    if name == "map":
        return {chip:synth("candidate", [src/"candidate.v"], out/chip, Path(".aisl/ihp"))
                for chip, src in [("ribbon", FORGE/"ribbon"), *[(c,HERE/c) for c in CHIPS]]}
    if name == "scan":
        from score import discover
        return discover()
    if name in ("rtl","cells"):
        records = read(run,"scan")
        return {c:simulate(records,c,HERE/c/"candidate.v" if name=="rtl"
                           else prior(run,"map")/c/"cells.v") for c in CHIPS}
    if name == "audit":
        from verify import audit
        return audit(*(read(run, key) for key in ("scan","rtl","cells","map")))
    raise ValueError(name)


if __name__ == "__main__":
    name, run, out = sys.argv[1:]
    result = stage(name, Path(run), Path(out))
    (Path(out)/"result.json").write_text(json.dumps(result,sort_keys=True)+"\n")
    if name in ("map","audit"):
        print(json.dumps(result))
