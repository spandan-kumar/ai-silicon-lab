# SPDX-License-Identifier: MIT
"""Learn a Protocol Forge rev. 1 peripheral using only reset-and-probe queries."""

WIDTHS = range(1, 64)
QUIET = 64


def _cover():
    """Visit witnesses for all ordered pairs of bins, independent of the cuts."""
    for w in WIDTHS:
        yield w, w
    for w in range(1, 63):
        yield w, w + 1
        yield w + 1, w
    for w in range(3, 64):
        yield 1, w
        yield w, 1
    for w in range(2, 62):
        yield 63, w
        yield w, 63


def _probes():
    """Combine reversed non-diagonal pairs, once all diagonals agree."""
    for x, y in _cover():
        if x == y:
            yield x, x
        elif x < y:
            yield x, y, x


def _checked(response, word):
    if not isinstance(response, (list, tuple)) or len(response) != len(word):
        raise ValueError(f"wrong response count for {word}")
    for row in response:
        if (not isinstance(row, (list, tuple)) or len(row) != 3
                or any(type(v) is not int for v in row)
                or not (1 <= row[0] <= 3 and 4 <= row[1] <= 31 and 1 <= row[2] <= 31)):
            raise ValueError(f"invalid settled response for {word}: {row!r}")
    return tuple(map(tuple, response))


def learn(query):
    """Return a behaviorally equivalent dict. query(list[int]) resets on every call.

    Responses are one [mask, delay, duration] triple per input, with no state
    visibility. Queries use at most three pulses, with fully settled responses.
    """
    return _fit(query, _probes())


def _fit(query, probes):
    seen = {}

    def ask(*word):
        if word not in seen:
            result = _checked(query(list(word)), word)
            for n in range(1, len(word)+1):
                prefix = word[:n]
                if seen.setdefault(prefix, result[:n]) != result[:n]:
                    raise ValueError(f"inconsistent reset or response at {prefix}")
        return seen[word]

    # Diagonals precede all other probes. If none distinguishes the states,
    # a discriminating width cannot change reset to state 1. Thus if x is
    # a discriminator, [x,y,x] also tests [y,x] from the reset state.
    witness = None
    for word in probes:
        result = ask(*word)
        x, y = word[:2]
        if result[1] != seen[(y,)][0]:
            witness = x, y, result[1]
            break
        if len(word) == 3 and result[2] != seen[(x,)][0]:
            witness = y, x, result[2]
            break
    if witness is None:
        # The other state is unreachable or has identical observable behavior.
        rows = {w: ((0, *seen[(w,)][0]),) * 2 for w in WIDTHS}
    else:
        p, d, changed = witness
        identify = {seen[(d,)][0]: 0, changed: 1}

        def step(prefix, w):
            output, tail = ask(*prefix, w, d)[-2:]
            if tail not in identify:
                raise ValueError(f"third state signature after {prefix + (w,)}")
            return (identify[tail], *output)

        rows = {w: (step((), w), step((p,), w)) for w in WIDTHS}

    cuts = [w for w in range(1, 63) if rows[w] != rows[w + 1]]
    if len(cuts) > 3:
        raise ValueError(f"more than three observable cuts: {cuts}")
    # Equivalent bins may be split at arbitrary widths without changing behavior.
    for w in WIDTHS:
        if len(cuts) == 3:
            break
        if w not in cuts:
            cuts.append(w)
    cuts.sort()
    rules = [list(rows[w][state]) for state in (0, 1) for w in cuts + [63]]

    # Refuse contradictions in the observed corpus, even for off-model targets.
    for word, outputs in seen.items():
        state = 0
        for w, output in zip(word, outputs):
            state, *predicted = rows[w][state]
            if tuple(predicted) != output:
                raise ValueError(f"responses contradict inferred state model for {word}")
    return {"cuts": cuts, "rules": rules}


def learn_pins(probe):
    """Learn from aligned, full-byte uio_out samples of an isolated peripheral.

    probe takes a fresh, configured target in state 0 and clocks one input bit
    per tick. The caller is responsible for checking OE, unknowns and reset.
    """
    def query(widths):
        samples = [0] * 12
        falls = []
        for width in widths:
            samples.extend([1] * width)
            falls.append(len(samples))
            samples.extend([0] * QUIET)
        observed = list(probe(samples))
        if len(observed) != len(samples):
            raise ValueError("capture length mismatch")
        if any(type(v) is not int or v not in (0, 2, 4, 6) for v in observed):
            raise ValueError("invalid output sample")
        if any(observed[:falls[0]]):
            raise ValueError("unexpected response before first fall")
        result = []
        for i, fall in enumerate(falls):
            limit = falls[i + 1] if i + 1 < len(falls) else len(samples)
            window = observed[fall:limit]
            active = [j for j, v in enumerate(window) if v]
            if not active:
                raise ValueError(f"missing pulse after fall at {fall}")
            delay, end = active[0], active[-1] + 1
            if len(set(window[delay:end])) != 1:
                raise ValueError(f"multiple levels in pulse after fall at {fall}")
            result.append([window[delay] >> 1, delay, end - delay])
        return result

    return learn(query)
