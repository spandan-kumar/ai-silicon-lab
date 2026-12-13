# SPDX-License-Identifier: MIT
"""Pack an arbitrary width-indexed Mealy table into Expanded Ribbon commands."""


def _sequence(seq, low, high):
    if not isinstance(seq, (list, tuple)) or not low <= len(seq) <= high:
        raise ValueError(f"expected a sequence with {low}..{high} elements")
    return seq


def _encode(row, states):
    nxt, mask, delay, duration = _sequence(row, 4, 4)
    bounds = ((0, states-1), (1, 3), (4, 31), (1, 31))
    if any(type(v) is not int or not lo <= v <= hi for v, (lo, hi) in zip(row, bounds)):
        raise ValueError(f"invalid transition {row!r} for {states} states")
    return (nxt << 12) | (mask << 10) | ((delay-4) << 5) | duration


def commands(rows):
    """Accept rows[state][width-1] = [next_state, mask, delay, duration]."""
    states = len(_sequence(rows, 1, 8))
    for row in rows:
        _sequence(row, 63, 63)
    image = 0
    classes = {}
    for width, column in enumerate(zip(*rows), 1):
        key = tuple(_encode(cell, states) for cell in column)
        # A symbol can be shared only when every state's transition agrees.
        if key not in classes:
            if len(classes) == 8:
                raise ValueError("more than eight distinct transition columns")
            symbol = classes[key] = len(classes)
            for state, entry in enumerate(key):
                image |= entry << (15 * (state * 8 + symbol))
        image |= classes[key] << (960 + 3 * width)
    return [0] + [64 | ((image >> pos) & 63) for pos in range(1146, -1, -6)] + [1]
