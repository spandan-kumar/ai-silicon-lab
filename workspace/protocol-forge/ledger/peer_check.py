#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run Ledger's attacks against Ribbon and altered copies of its RTL."""
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import arena


def main():
    attacks = list(runpy.run_path(str(ROOT / "attacks/ledger.py"))["cases"]())
    mutations = {
        "late-onset": ("lo <= i[4:0]", "lo < i[4:0]"),
        "late-expiry": ("i[5:0] < hi", "i[5:0] <= hi"),
        "truncate": ("{1'b0,ribbon0[57:1]}", "{2'b0,ribbon0[56:1]}"),
        "wrap": ("{1'b0,ribbon0[57:1]}", "{ribbon0[0],ribbon0[57:1]}"),
        "lost-overlap": ("| (span & {58{mask[0]}})", "^ (span & {58{mask[0]}})"),
        "reversed-mask": ("row[12:11]", "{row[11],row[12]}"),
        "state-stuck": ("state <= row[13]", "state <= 1'b0"),
        "threshold": ("width <= cut0", "width < cut0"),
    }
    original = (ROOT / "ribbon/candidate.v").read_text()
    arena.evaluate("ribbon", attacks)
    for label, (before, after) in mutations.items():
        if before not in original:
            raise ValueError(f"stale mutation {label}")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "altered.v"
            path.write_text(original.replace(before, after))
            compiler, exe = arena.build("ribbon", tmp, [path])
            for name, p, widths, gaps in attacks:
                try:
                    arena.run_case(compiler, exe, p, widths, gaps)
                except AssertionError as error:
                    print(label, name, error)
                    break
            else:
                raise AssertionError(f"{label} survived")


if __name__ == "__main__":
    main()
