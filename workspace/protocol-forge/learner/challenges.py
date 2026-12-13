# SPDX-License-Identifier: MIT
"""Profiles with observably distinct states hidden by nearly equal rule tables."""


def singleton(access, discriminator):
    cuts = [60, 61, 62]
    # The last three widths are singleton bins. Only the access width goes
    # from reset to state 1. Only a discriminator reveals the state change.
    rules = [[int(w == access), 1, 31, 31] for w in cuts + [63]]
    rules += [[int(w != discriminator), 2 if w == discriminator else 1, 31, 31]
              for w in cuts + [63]]
    return {"cuts": cuts, "rules": rules}


def cases():
    for a, d in ((61, 63), (63, 61), (61, 62)):
        widths = [a, d, d, a, 1, d, d, a, a, d] * 3
        yield f"hidden_{a}_{d}", singleton(a, d), widths, [2] * len(widths)
    # State 0 schedules a long-delayed interval. State 1 can launch
    # a shorter and earlier one but will never cancel a pending interval.
    profile = {
        "cuts": [1, 2, 62],
        "rules": [
            [1, 1, 31, 31], [0, 3, 4, 1], [0, 1, 5, 2], [1, 2, 4, 1],
            [0, 2, 4, 1], [1, 1, 4, 31], [1, 2, 31, 31], [0, 3, 31, 31],
        ]
    }
    widths = ([1] * 44 + [2] * 11 + [3, 62, 63]) * 3
    yield "overlapping_hidden_state", profile, widths, [2] * len(widths)
