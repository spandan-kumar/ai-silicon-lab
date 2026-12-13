# SPDX-License-Identifier: MIT
"""Full transcript check for the frozen learner at 8c45cb1.

Reads only learner-side observations and access words. No teacher internals.
"""

def _mismatch(learner, rows):
    # Membership probes cache every prefix. Replay each observed edge exactly
    # once in length order, so the first mismatch is a shortest observed one.
    reached = {(): 0}
    first = None
    for word in sorted(learner._seen, key=len):
        observations = learner._seen[word]
        parent = word[:-1]
        if (not word or len(observations) != len(word) or parent not in reached
                or (parent and observations[:-1] != learner._seen[parent])):
            raise ValueError("inconsistent prefix transcript")
        edge = rows[reached[parent]][word[-1]-1]
        if tuple(edge[1:]) != observations[-1] and first is None:
            first = word
        reached[word] = edge[0]
    return first


def refine(learner, counterexamples=()):
    """Fit every retained probe, including extra bisection queries.

    counterexamples are independently obtained input words, never a held-out
    evaluation witness. Refinement does not certify unseen traces.
    """
    rows = learner.learn(counterexamples)
    while True:
        word = _mismatch(learner, rows)
        if word is None:
            return rows
        # A bisection query is access + residual. Reuse its longest known
        # representative prefix, so the residual is no longer than the probe
        # that drove bisection. Preserve the caller's discovery depth budget.
        index = max((i for i, a in enumerate(learner._access)
                     if word[:len(a)] == a), key=lambda i: len(learner._access[i]))
        residual = word[len(learner._access[index]):]
        if not residual or residual in learner._suffixes:
            raise ValueError(f"unresolved training contradiction at {word}")
        # Distinguish the same suffix after *every* transition. Replaying it
        # only at the failing access left [3,1,2,2] wrong in the regression.
        learner._suffixes.append(residual)
        previous = len(rows)
        rows = learner.learn()
        if len(rows) <= previous:
            raise ValueError(f"refinement made no progress at {word}")
