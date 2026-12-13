#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise both RTL teaching directions on deliberately hidden-state profiles."""
from pathlib import Path
import json
import sys
import tempfile

from challenges import cases
from test_learn import equivalent

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arena
import teach


def main():
    for teacher, student in (("ledger", "ribbon"), ("ribbon", "ledger")):
        with tempfile.TemporaryDirectory() as work:
            encode, image = arena.build(student, work)
            for name, profile, widths, gaps in cases():
                transfer = teach.transfer(teacher, student, profile, seed=1629)
                recovered = transfer["inferred"]
                witness = equivalent(profile, recovered)
                if witness is not None:
                    raise AssertionError((name, teacher, student, witness))
                checked, _, _ = arena.run_case(encode, image, profile, widths, gaps, recovered)
                print(json.dumps({
                    "case": name,
                    "teacher": teacher,
                    "student": student,
                    "queries": transfer["queries"],
                    "training_clocks": transfer["training_clocks"],
                    "training_sha256": transfer["training_sha256"],
                    "transfer_ticks": transfer["ticks"],
                    "transfer_sha256": transfer["pins_sha256"],
                    "challenge_ticks": checked["ticks"],
                    "challenge_sha256": checked["pins_sha256"],
                }, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
