# SPDX-License-Identifier: MIT
"""Adversarial traces for an implementation that ORs into a future bitmap."""


def cases():
    # A long interval near the far end of the horizon. Guard against the
    # final bit being dropped, or a shadow reappearing after wrap.
    p = dict(cuts=[1, 2, 62], rules=[[1-s, m, d, n] for s in (0, 1)
                                   for m, d, n in [(1+s, 31, 31), (2-s, 4, 1),
                                                   (3, 31, 1), (3, 4, 31)]])
    yield "ledger_wrap", p, [1, 2, 1, 3, 63, 2, 1], [131, 2, 2, 81, 2, 62, 121]
    # Two one-clock pulses share a tick,
    # then an exact one-clock low gap. Expose inclusive/exclusive errors.
    p = dict(cuts=[1, 2, 3], rules=[[0, 1, 31, 1], [0, 2, 27, 1],
                                    [0, 1, 24, 31], [0, 3, 4, 1]] * 2)
    yield "ledger_adjacent", p, [1, 2, 3, 4], [2, 2, 47, 79]
    # Newly injected, overlapping lanes. Inputs continue advancing the
    # state while the oldest responses still occupy the output.
    p = dict(cuts=[1, 3, 5], rules=[
        [1, 1, 31, 31], [0, 2, 4, 1], [1, 3, 21, 7], [1, 2, 4, 31],
        [0, 2, 4, 1], [1, 3, 30, 2], [0, 1, 12, 28], [0, 3, 4, 1]])
    widths = [1] * 34 + [3, 2, 4, 6, 1, 2, 5, 1, 1] * 4
    yield "ledger_overlap", p, widths, [2] * len(widths)
    # Seven simultaneous arrivals with unequal expiry. All thresholds hit.
    widths = [4, 3, 3, 2, 2, 1, 1]
    waits = [4 + sum(x + 2 for x in widths[i+1:]) for i in range(len(widths))]
    rules = [[0, 1, 4, 1] for _ in range(8)]
    for i, (w, d) in enumerate(zip(widths, waits)):
        rules[(i % 2) * 4 + w - 1] = [1-(i % 2), 1+(i % 3), d, 1+5*i]
    yield "ledger_fanin", dict(cuts=[1, 2, 3], rules=rules), widths, [2] * len(widths)
