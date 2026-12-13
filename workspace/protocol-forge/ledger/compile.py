# SPDX-License-Identifier: MIT
"""Ledger profile encoder. Input widths and all timing fields are in clocks."""


def _uint(v, lo, hi):
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError(f"expected integer in [{lo},{hi}], got {v!r}")
    return v


def commands(profile):
    cuts, rules = profile["cuts"], profile["rules"]
    if len(cuts) != 3 or len(rules) != 8:
        raise ValueError("need three cuts and eight rules")
    bits = sum(_uint(c, 1, 62) << (6 * i) for i, c in enumerate(cuts))
    if not cuts[0] < cuts[1] < cuts[2]:
        raise ValueError("cuts must strictly increase")
    for i, (state, mask, delay, duration) in enumerate(rules):
        row = (_uint(state, 0, 1) << 12 |
               _uint(mask, 1, 3) << 10 |
               (_uint(delay, 4, 31) - 4) << 5 |
               (_uint(duration, 1, 31) - 1))
        bits |= row << (18 + 13 * i)
    return [0x40] + [(bits >> shift) & 63 for shift in range(120, -1, -6)] + [0x41]
