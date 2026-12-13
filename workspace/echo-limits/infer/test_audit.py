# SPDX-License-Identifier: MIT
"""Regression for a feedback query missed by the original conjecture builder."""

import unittest

from audit import refine
from machine import Learner
from test_machine import walk, witness


def midpoint_teacher():
    """Detect [2,2,1,2] anywhere and [1,2,2] only at the beginning."""
    # Column zero is width 1. Column one is width 2. All other inputs
    # return to the ordinary prefix-search state (3).
    transitions = [(1, 4), (3, 2), (3, 5), (3, 4), (3, 5), (6, 5), (3, 4)]
    rows = []
    for state, (one, two) in enumerate(transitions):
        mask = {2: 3, 6: 2}.get(state, 1)
        rows.append([[one, 1, 4, 1], [two, mask, 4, 1]]
                    + [[3, 1, 4, 1] for _ in range(61)])
    return rows


class TestAudit(unittest.TestCase):
    def test_unassisted_discovery_omits_midpoint(self):
        teacher = midpoint_teacher()
        history = []

        def query(word):
            history.append(word)
            return walk(teacher, word)

        engine = Learner(query)
        before = engine.learn()
        self.assertEqual(len(before), 4)
        self.assertEqual(witness(teacher, before), [1, 2, 2])
        missed = [w for w in history if walk(teacher, w) != walk(before, w)]
        self.assertEqual(missed, [[1, 2, 2, 1, 2]])
        self.assertEqual(len(history), 5036)
        after = refine(engine)
        self.assertIsNone(witness(teacher, after))
        self.assertEqual(len(after), 7)
        self.assertTrue(all(walk(teacher, w) == walk(after, w) for w in history))
        self.assertLessEqual(engine.longest, 15)
        total = len(history)
        self.assertEqual(refine(engine), after)
        self.assertEqual(len(history), total)

    def test_refine_independent_word(self):
        teacher = midpoint_teacher()
        engine = Learner(lambda word: walk(teacher, word))
        self.assertIsNone(witness(teacher, refine(engine, [[1, 2, 2, 1, 2]])))

    def test_reject_inconsistent_cache(self):
        engine = Learner(lambda word: [[2, 6, 4]] * len(word))
        refine(engine)
        engine._seen[1, 1, 1] = ((2, 6, 4), (1, 9, 1), (2, 6, 4))
        with self.assertRaisesRegex(ValueError, "inconsistent prefix"):
            refine(engine)

    def test_reject_overflow_after_replay(self):
        teacher = midpoint_teacher()
        engine = Learner(lambda word: walk(teacher, word), max_states=4)
        self.assertEqual(len(engine.learn()), 4)
        with self.assertRaisesRegex(ValueError, "state bound"):
            refine(engine)


if __name__ == "__main__":
    unittest.main()
