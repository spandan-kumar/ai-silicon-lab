# SPDX-License-Identifier: MIT
"""Pack a width-indexed Mealy table into a shared circular transition store."""
from functools import lru_cache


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


def _recipes(columns):
    # Each recipe lists the predicate and a representative output column.
    # Last predicate is the implicit default. Try compact forms before
    # allowing multiple classes to stand for the same transition column.
    odd, even = columns[::2], columns[1::2]
    if len(set(odd)) == len(set(even)) == 1 and odd[0] != even[0]:
        yield [(64, odd[0]), (0, even[0])]
    for default in dict.fromkeys(columns):
        tests = [(64+w, c) for w, c in enumerate(columns, 1) if c != default]
        if len(tests) <= 7:
            yield tests + [(0, default)]
    thresholds = [(w, a) for w, (a, b) in enumerate(zip(columns, columns[1:]), 1)
                  if a != b]
    if len(thresholds) <= 7:
        yield thresholds + [(0, columns[-1])]
    # Test singleton exceptions first, then thresholds on the remainder.
    spots = [(64+w, c) for w, c in enumerate(columns, 1)
             if 1 < w < 63 and columns[w-2] == columns[w] != c]
    if 1 <= len(spots) <= 7:
        skip = {op-64 for op, _ in spots}
        rest = [(w, c) for w, c in enumerate(columns, 1) if w not in skip]
        tests = spots + [(w, a) for (w, a), (_, b) in zip(rest, rest[1:]) if a != b]
        if len(tests) <= 7:
            yield tests + [(0, rest[-1][1])]


def _pack(rows):
    # Only identical cells may overlap. Fix state zero's offset by
    # rotational symmetry, then search all compatible placements.
    unique = tuple(dict.fromkeys(rows))

    @lru_cache(maxsize=4096)
    def place(index, slots):
        if index == len(unique):
            return (), slots
        row = unique[index]
        fits = []
        for off in range(16 if index else 1):
            trial = list(slots)
            for symbol, cell in enumerate(row):
                slot = (off+symbol) % 16
                if trial[slot] not in (0, cell):
                    break
                trial[slot] = cell
            else:
                fits.append((-trial.count(0), off, tuple(trial)))
        for _, off, trial in sorted(fits):
            found = place(index+1, trial)
            if found:
                offsets, final = found
                return (off, *offsets), final
        return None

    packed = place(0, (0,)*16)
    if packed:
        offsets, slots = packed
        return [offsets[unique.index(row)] for row in rows], slots
    return None


def commands(rows):
    """Accept rows[state][width-1] = [next_state, mask, delay, duration]."""
    states = len(_sequence(rows, 1, 8))
    for row in rows:
        _sequence(row, 63, 63)
    columns = [tuple(_encode(c, states) for c in col) for col in zip(*rows)]
    if len(set(columns)) > 8:
        raise ValueError("more than eight distinct columns")
    if len({v for col in columns for v in col}) > 16:
        raise ValueError("more than sixteen distinct transitions")
    failures = 0
    for recipe in _recipes(columns):
        # Default is class zero. Predicate i selects class i+1.
        table = list(zip(*(c for _, c in (recipe[-1:] + recipe[:-1]))))
        result = _pack(table)
        if result:
            offsets, slots = result
            image = sum(v << (15*i) for i, v in enumerate(slots))
            image |= sum(off << (240+4*s) for s, off in enumerate(offsets))
            image |= sum(op << (272+7*i) for i, (op, _) in enumerate(recipe[:-1]))
            return [0] + [64 | ((image >> pos) & 63) for pos in range(318, -1, -6)] + [1]
        failures += 1
    if failures:
        raise ValueError("no compatible circular placement for generated predicates")
    raise ValueError("no matching seven-predicate recipe")
