# SPDX-License-Identifier: MIT
"""Independent construction, black-box learning and all-width product replay."""

import random
import unittest
from collections import deque

from machine import Learner, learn


def walk(machine, word):
    result = []
    state = 0
    for w in word:
        row = machine[state][w-1]
        state = row[0]
        result.append(row[1:])
    return result


def witness(a, b):
    """Shortest distinguishing word by breadth-first product traversal."""
    pending = deque([(0, 0, [])])
    seen = {(0, 0)}
    while pending:
        i, j, word = pending.popleft()
        for w in range(1, 64):
            e = a[i][w-1]
            f = b[j][w-1]
            if e[1:] != f[1:]:
                return word + [w]
            pair = e[0], f[0]
            if pair not in seen:
                seen.add(pair)
                pending.append((*pair, word + [w]))
    return None


def counter(n, visible=False):
    return [[[(q+1) % n, 1, 4 + (q if visible else int(q == n-1)), 1]
             for w in range(1, 64)] for q in range(n)]


def keyhole(key):
    # Reset on a wrong width. A single rare unlocking word reveals state.
    return [[[((q+1) % len(key)) if w == expected else 0,
              1 + int(q == len(key)-1 and w == expected), 4, 2]
             for w in range(1, 64)] for q, expected in enumerate(key)]


def random_machine(n, seed):
    rng = random.Random(seed)
    return [[[rng.randrange(n), rng.randint(1, 3), rng.randint(4, 31), rng.randint(1, 31)]
             for _ in range(63)] for _ in range(n)]


def fit(machine):
    engine = Learner(lambda word: walk(machine, word))
    guess = engine.learn()
    if engine.longest > 15 or engine.queries > 9328:
        raise AssertionError("discovery bound exceeded")
    return engine, guess, witness(machine, guess)


class TestMachines(unittest.TestCase):
    def test_random(self):
        for n in range(3, 9):
            for seed in range(10):
                target = random_machine(n, n*100 + seed)
                _, guess, difference = fit(target)
                self.assertIsNone(difference)
                self.assertEqual(n, len(guess))

    def test_deep_ambiguity(self):
        for n in range(1, 9):
            for target in [counter(n), keyhole([47]*n), keyhole(list(range(38, 38+n)))]:
                _, guess, difference = fit(target)
                self.assertIsNone(difference, (n, difference))
                self.assertEqual(n, len(guess))

    def test_exact_pairs(self):
        for a, d in [(9, 34), (18, 59), (1, 63), (31, 31)]:
            _, guess, difference = fit(keyhole([a, d]))
            self.assertIsNone(difference)
            self.assertEqual(2, len(guess))

    def test_equivalent_states(self):
        machine = counter(8)
        for row in machine:
            for edge in row:
                edge[2] = 7
        _, guess, difference = fit(machine)
        self.assertIsNone(difference)
        self.assertEqual(len(guess), 1)

    def test_known_blind_spot_and_independent_refinement(self):
        # A construction local to this test. No challenge witnesses are used.
        key = [12, 49, 5, 42, 19, 41, 33, 7]
        target = keyhole(key)
        engine, guess, difference = fit(target)
        self.assertEqual(difference, key)
        self.assertEqual(len(guess), 1)
        before = engine.queries
        fixed = engine.learn(counterexamples=[difference])
        self.assertIsNone(witness(target, fixed))
        self.assertEqual(len(fixed), 8)
        after = engine.queries
        self.assertGreater(after, before)
        self.assertEqual(fixed, engine.learn())
        self.assertEqual(after, engine.queries)
        self.assertEqual(fixed, learn(lambda word: walk(target, word), counterexamples=[key]))

    def test_overflow(self):
        for cap in (1, 4, 7, 8):
            with self.assertRaisesRegex(ValueError, "state bound"):
                learn(lambda word: walk(counter(cap+1, visible=True), word), max_states=cap)
        for cap in (0, 9, 2.0, True):
            with self.assertRaisesRegex(ValueError, "max_states"):
                learn(lambda _: [], cap)

    def test_contradiction(self):
        with self.assertRaisesRegex(ValueError, "contradictory"):
            learn(lambda word: [[1, 4 + len(word), 1]] * len(word))
        for bad in ([0, 4, 1], [1, 3, 1], [1, 31, 32], [True, 6, 3], []):
            with self.assertRaisesRegex(ValueError, "invalid pulse"):
                learn(lambda word: [bad] * len(word))
        with self.assertRaisesRegex(ValueError, "one settled"):
            learn(lambda word: [])
        for word in ([], [True], [0], [64]):
            with self.assertRaisesRegex(ValueError, "counterexample"):
                learn(lambda _: [], counterexamples=[word])


if __name__ == "__main__":
    unittest.main()
