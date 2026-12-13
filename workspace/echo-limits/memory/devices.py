# SPDX-License-Identifier: MIT
"""Resettable, causal width transducers outside the Echo v1 contract."""

RTL_CASE = "memory-bank"


def _probe(step):
    def probe(samples):
        width = state = 0
        deadlines = {}
        observed = bytearray()
        for tick, high in enumerate(samples):
            if high:
                width += 1
            elif width:
                state, mask, delay, length = step(state, width)
                width = 0
                for t in range(tick + delay, tick + delay + length):
                    deadlines[t] = deadlines.get(t, 0) | (mask << 1)
            observed.append(deadlines.pop(tick, 0))
        return bytes(observed)
    return probe


def _bank(state, width):
    # Phase zero and phase two differ only on the long-width class.
    mask = 2 if state == 1 else 3 if state == 2 and width > 22 else 1
    return (state + 1) % 3, mask, 5, 3


def _octave(state, width):
    # Every eighth request has a one-tick wider ACK.
    return (state + 1) % 8, 1, 9, 2 + int(state == 7)


def _pair(state, width):
    # Previous-width equality and current-width equality require four
    # different cuts even though only one bit of state is needed.
    return int(width == 17), 1 + int(state and width == 43), 6, 2


def _stack(state, width):
    # Two-bit saturating credit counter, charged by a large symbol.
    new = min(3, state + 1) if width >= 32 else max(0, state - 1)
    return new, 3 if state == 3 else 1, 4, 2


def _parity(state, width):
    # Three consecutive parity samples form a 3-bit shift register.
    # Its oldest bit selects the delay of the NEXT transaction.
    return ((state << 1) | (width & 1)) & 7, 1, 9 - (state >> 2), 1


def _octet(state, width):
    # Five contiguous, immediately visible response classes.
    return 0, 1, 8 + min(4, (width-1) // 8), 3


def _triplet(state, width):
    # Error visible to a single width used as discriminator.
    return (state + 1) % 3, 1 + state, 5, 4


def _history(state, width):
    # Four-bit transaction counter with an overflow response only when
    # the current request addresses a status register.
    return (state + 1) & 15, 3 if state == 15 and width == 32 else 2, 11, 3


def _prefix(state, width):
    # Prefix detector with a single persistent alternate page. Start symbol
    # occurs only once, so failure transitions need just one comparison.
    key = (26, 53, 11, 39, 33, 13, 61)
    if state == len(key):
        return state, 2, 15, 2
    new = state + 1 if width == key[state] else int(width == key[0])
    return new, 2, 14, 2


def _address(state, width):
    # Remember two previous length classes. A descending address sequence
    # forms a command, leaving its individual pairs and reversals silent.
    short, long = width <= 16, width >= 48
    new = 1 if long else 2 if state == 1 and not short else 0
    return new, 1, 7, 1 + int(state == 2 and short)


# All held-out witnesses have quiet gaps. An overlap response cannot be
# blamed for a failed prediction. Study overlapping words separately.
DEVICES = {
    RTL_CASE: (_bank, [3, 7, 23]),
    "memory-octave": (_octave, [1] * 8),
    "memory-pair": (_pair, [17, 43]),
    "memory-stack": (_stack, [32, 32, 32, 1]),
    "memory-parity": (_parity, [3, 6, 9, 12]),
    "memory-octet": (_octet, [1, 9, 17, 25, 33]),
    "memory-triplet": (_triplet, [2, 3, 4]),
    "memory-history": (_history, [1] * 15 + [32]),
    "memory-prefix": (_prefix, [26, 53, 11, 39, 33, 13, 61, 1]),
    "memory-address": (_address, [48, 32, 16]),
}


def cases():
    for name, (step, witness) in DEVICES.items():
        yield name, _probe(step), [(width, 64) for width in witness]
