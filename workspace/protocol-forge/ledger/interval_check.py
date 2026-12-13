#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Prove the interval law, then require a real counterexample after mutation."""
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def main():
    source = (HERE / "interval.v").read_text()
    # Hold for one extra clock on each launch.
    changed = source.replace("pending[i] ? duration - 1'b1", "pending[i] ? duration")
    if source == changed:
        raise ValueError("stale interval mutation")
    for name, rtl, switch in [("base", source, "-verify"), ("late", changed, "-falsify")]:
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "interval.v").write_text(rtl)
            script = ("read_verilog -sv interval.v; prep -top interval; "
                      f"sat {switch} -prove ok 1 -show-inputs")
            run = subprocess.run(["yosys", "-p", script], cwd=tmp,
                                 capture_output=True, text=True, timeout=60)
            output = run.stdout + run.stderr
            if run.returncode:
                raise RuntimeError(f"{name}: yosys exited {run.returncode}\n{output}")
            start = output.index("SAT proof finished")
            print(name, output[start:].splitlines()[0])
            if name == "late":
                print(output[output.index("Signal Name", start):output.index("End of script", start)].strip())


if __name__ == "__main__":
    main()
