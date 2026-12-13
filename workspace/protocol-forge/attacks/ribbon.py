"""Schedule stressors for sparse pending-event implementations."""
# SPDX-License-Identifier: MIT


def cases():
    # 21 intervals can be outstanding at 3-clock spacing. A short train
    # launches while long-latency events are still active from earlier bursts.
    dense = {"cuts": [1, 2, 3], "rules": [
        [1, 1, 31, 31], [0, 2, 4, 1], [1, 2, 16, 2], [0, 3, 8, 31],
        [0, 2, 31, 31], [1, 3, 4, 1], [0, 1, 19, 1], [0, 2, 6, 1],
    ]}
    widths = ([1]*23 + [2, 3, 4]) * 5
    yield "ribbon_depth", dense, widths, [2]*len(widths)

    # The first four events have fall times 1,5,10,16 and start together
    # on clock 32. Repeated overlaps isolate any dropped end or stale pixel.
    collide = {"cuts": [1, 2, 3], "rules": [
        [0, 1, 31, 1], [0, 2, 27, 1], [0, 3, 22, 3], [1, 2, 16, 2],
        [1, 1, 31, 4], [1, 1, 27, 1], [1, 2, 22, 5], [0, 1, 16, 31],
    ]}
    yield "ribbon_fanin", collide, [1, 2, 3, 4]*12, [2, 2, 2, 52]*12

    # Launch order differs from classification order, one contribution
    # abuts another, and the periodic pattern drifts across counter wraps.
    reverse = {"cuts": [1, 2, 62], "rules": [
        [1, 1, 31, 1], [1, 2, 31, 6], [0, 1, 6, 21], [1, 2, 31, 31],
        [0, 2, 4, 1], [1, 3, 4, 26], [0, 1, 4, 1], [0, 3, 4, 2],
    ]}
    yield "ribbon_rollover", reverse, [1, 2, 3, 63]*17, [2, 2, 2, 67]*17
