#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run only Ribbon's adversarial corpus against Ledger and temporary mutants."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import arena


MUTATIONS = {
    "ignore_retrigger": ("else if (launch) left <=", "else if (launch && left == 0) left <="),
    "truncate_tap": ("history[rule[9:5]]", "history[rule[8:5]]"),
    "cancel_collision": ("{|lane2,|lane1}", "{|lane2,^lane1}"),
    "stale_history": ("running && valid && match_row[r]", "running && match_row[r]"),
    "first_cut_equality": ("width > program_bits[5:0]", "width >= program_bits[5:0]"),
}


def check():
    source = (ROOT / "ledger/candidate.v").read_text()
    attacks = list(runpy.run_path(str(ROOT / "attacks/ribbon.py"))["cases"]())
    outcomes = {}
    for name, edit in [("original", None), *MUTATIONS.items()]:
        text = source
        if edit is not None:
            old, new = edit
            if text.count(old) != 1:
                raise ValueError(f"Ledger changed. Review {name} mutation.")
            text = text.replace(old, new)
        mismatches = {}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "candidate.v"
            path.write_text(text)
            compiler, exe = arena.build("ledger", tmp, [path])
            for label, profile, widths, gaps in attacks:
                try:
                    arena.run_case(compiler, exe, profile, widths, gaps)
                except AssertionError as exc:
                    # A failed build or missing trace is not a detected mutation.
                    if not str(exc).startswith("tick "):
                        raise
                    mismatches[label] = str(exc)
        outcomes[name] = {"sha256": hashlib.sha256(text.encode()).hexdigest(),
                          "first_mismatch": mismatches}
    detected = sum(bool(outcomes[m]["first_mismatch"]) for m in MUTATIONS)
    print(json.dumps({"cases": [a[0] for a in attacks], "subjects": outcomes,
                      "mutants": len(MUTATIONS), "detected": detected}, indent=2))
    if outcomes["original"]["first_mismatch"]:
        raise SystemExit("Ledger mismatch on unmodified RTL")
    if detected != len(MUTATIONS):
        raise SystemExit("surviving mutant")


if __name__ == "__main__":
    check()
