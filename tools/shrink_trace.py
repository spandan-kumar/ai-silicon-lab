"""Reduce a deterministic failure to a deletion-minimal list of events.

The callback must identify the target failure. Build errors and timeouts should
propagate instead of being treated as witnesses. Empty traces are not tested.
"""


def minimize(events, fails):
    current = list(events)
    if not current or not fails(current):
        raise ValueError("expected a reproducing non-empty trace")
    size = max(1, len(current)//2)
    while size:
        i = 0
        while i < len(current) and len(current) > 1:
            trial = current[:i] + current[i+size:]
            if trial and fails(trial):
                current = trial
                i = 0
            else:
                i += size
        size //= 2
    if not fails(current):
        raise RuntimeError("failure was not deterministic")
    return current
