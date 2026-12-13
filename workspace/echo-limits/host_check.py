"""Check a local tt-loom preflight against the sealed device campaign."""
from collections import Counter
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from memory import devices as memory
from timing import devices as timing

ROOT = Path(__file__).resolve().parents[2]
HOST = "cbe1b7e98482126e01113c5c9a5567b3dbee0256"


def main(repo):
    saved = json.loads(gzip.decompress((ROOT/"experiments/echo-limits/evidence/scan.json.gz").read_bytes()))
    with tempfile.TemporaryDirectory() as tmp:
        for module in ("teach", "echo", "guard", "learn", "probe_meter", "shrink_trace"):
            code = subprocess.check_output(["git","-C",repo,"show",HOST+":tools/"+module+".py"])
            (Path(tmp)/(module+".py")).write_bytes(code)
        sys.path.insert(0,tmp)
        from teach import teach
        counts = Counter()
        for name, probe, _ in [*memory.cases(), *timing.cases()]:
            report = teach(probe)
            original = saved[name]["original"]
            if (report["status"] != original["status"] or
                    ("commands" in report) != (name=="memory-prefix") or
                    any(report["cost"][k] != sum(original[part][k] for part in ("training","validation"))
                        for k in ("calls","ticks"))):
                raise AssertionError(name)
            counts[report["status"]] += 1
        print(dict(counts))


if __name__ == "__main__":
    main(sys.argv[1])
