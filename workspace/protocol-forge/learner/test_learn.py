# SPDX-License-Identifier: MIT
"""Black-box training followed by exhaustive reachable-product checks."""

import itertools
import random
import unittest
from bisect import bisect_left
from collections import deque

from challenges import cases
from learn import _cover, _fit, _probes, learn, learn_pins


def lookup(machine, state, width):
    symbol = bisect_left(machine["cuts"], width)
    row = machine["rules"][4 * state + symbol]
    return row[0], row[1:]


def respond(machine, widths):
    state, output = 0, []
    for w in widths:
        state, response = lookup(machine, state, w)
        output.append(response)
    return output


def waveform(machine, samples):
    pins = [0] * len(samples)
    state = width = 0
    for tick, level in enumerate(samples):
        if level:
            width += 1
        elif width:
            state, (mask, delay, length) = lookup(machine, state, width)
            for i in range(tick + delay, tick + delay + length):
                pins[i] |= mask << 1
            width = 0
    return pins


def equivalent(a, b):
    """Explore all reachable state pairs and all input widths. Return a witness."""
    queue = deque([(0, 0, [])])
    reached = {(0, 0)}
    while queue:
        left, right, word = queue.popleft()
        for w in range(1, 64):
            l, lo = lookup(a, left, w)
            r, ro = lookup(b, right, w)
            if lo != ro:
                return word + [w]
            if (l, r) not in reached:
                queue.append((l, r, word + [w]))
                reached.add((l, r))
    return None


class LearnTests(unittest.TestCase):
    def check(self, machine):
        log = []

        def query(widths):
            self.assertIsInstance(widths, list)
            self.assertLessEqual(len(widths), 3)
            log.append(tuple(widths))
            return respond(machine, widths)

        clone = learn(query)
        self.assertEqual(len(log), len(set(log)))
        self.assertLessEqual(len(log), 371)
        self.assertLessEqual(sum(map(len, log)), 988)
        self.assertEqual(len(clone["cuts"]), 3)
        self.assertEqual(len(clone["rules"]), 8)
        self.assertTrue(all(0 < w < 63 for w in clone["cuts"]))
        self.assertEqual(sorted(set(clone["cuts"])), clone["cuts"])
        self.assertIsNone(equivalent(machine, clone))
        return clone, len(log)

    def test_pair_cover_every_possible_partition(self):
        # Integral image of probe points. A rectangle has a witness if
        # and only if its count by inclusion/exclusion is positive.
        prefix = [[0] * 64 for _ in range(64)]
        for x, y in _cover():
            prefix[x][y] = 1
        for x in range(1, 64):
            for y in range(1, 64):
                prefix[x][y] += prefix[x-1][y] + prefix[x][y-1] - prefix[x-1][y-1]
        self.assertEqual(prefix[63][63], 429)
        partitions = 0
        for cuts in itertools.combinations(range(1, 63), 3):
            bins = tuple(zip((0,) + cuts, cuts + (63,)))
            partitions += 1
            for (a, b), (c, d) in itertools.product(bins, repeat=2):
                count = prefix[b][d] - prefix[a][d] - prefix[b][c] + prefix[a][c]
                self.assertGreater(count, 0)
        self.assertEqual(partitions, 37820)

    def test_unreachable_hidden_or_equivalent_states(self):
        row = [[0, 1, 6, 3]] * 4
        unreachable = {"cuts": [1, 3, 19], "rules": row + [[1, 3, 4, 1]] * 4}
        equivalent_machine = {"cuts": [7, 22, 42], "rules": [[1, 1, 6, 3]] * 4 + row}
        a, ca = self.check(unreachable)
        b, cb = self.check(equivalent_machine)
        self.assertEqual((ca, cb), (246, 246))
        self.assertEqual(a, b)
        self.assertEqual(a["rules"], row * 2)

    def test_hidden_state_and_pin_captures(self):
        for name, profile, widths, gaps in cases():
            with self.subTest(name=name):
                clone, count = self.check(profile)
                self.assertEqual(clone, learn_pins(lambda x: waveform(profile, x)))
                samples = [0] * 12
                for w, gap in zip(widths, gaps):
                    samples += [1] * w + [0] * gap
                samples += [0] * 64
                self.assertEqual(waveform(clone, samples), waveform(profile, samples))
                if name == "hidden_61_63":
                    self.assertEqual(count, 309)
                    wrong = dict(profile, rules=profile["rules"][:4] * 2)
                    self.assertEqual(equivalent(profile, wrong), [61, 63])

    def test_compare_pair_only_probing(self):
        self.assertEqual(len(list(_probes())), 246)
        for name, profile, _, _ in cases():
            count = []
            def query(widths):
                count.append(len(widths))
                return respond(profile, widths)
            plain = _fit(query, _cover())
            self.assertLessEqual(len(count), 554)
            self.assertLessEqual(sum(count), 1171)
            self.assertIsNone(equivalent(profile, plain))
            old = len(count), sum(count)
            count.clear()
            self.assertIsNone(equivalent(profile, learn(query)))
            if name == 'hidden_63_61':
                self.assertEqual(old, (549, 1161))
                self.assertEqual((len(count), sum(count)), (368, 982))

    def test_random_multi_output(self):
        rng = random.Random(0x403F)
        for _ in range(256):
            profile = {"cuts": sorted(rng.sample(range(1, 63), 3)),
                       "rules": [[rng.randrange(2), rng.randint(1, 3),
                                  rng.randint(4, 31), rng.randint(1, 31)]
                                 for _ in range(8)]}
            self.check(profile)

    def test_transition_and_observability_patterns(self):
        # All 256 next-state functions × 16 possible state-difference sets.
        for transitions in range(256):
            for visible in range(16):
                rules = [[(transitions >> i) & 1,
                          1 + int(i >= 4 and (visible >> (i - 4)) & 1), 4, 1]
                         for i in range(8)]
                machine = {"cuts": [2, 31, 32], "rules": rules}
                clone = learn(lambda word: respond(machine, word))
                self.assertIsNone(equivalent(machine, clone), (transitions, visible))

    def test_bad_oracles(self):
        for invalid in ([], [[1, 4, 2]], [[1, 3, 1]] * 2, [[0, 5, 4]] * 2,
                        [[1, 4, 32]] * 2, [[True, 4, 1]] * 2):
            with self.assertRaises(ValueError):
                learn(lambda word: invalid)
        with self.assertRaisesRegex(ValueError, "cuts"):
            learn(lambda word: [[1, w % 5 + 4, 1] for w in word])
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            learn(lambda word: [[1, 4 if word[0] == word[1] else 5, 1]] * len(word))
        with self.assertRaisesRegex(ValueError, "third state"):
            learn(lambda word: [[1, 4+i, 1] for i in range(len(word))])
        with self.assertRaisesRegex(ValueError, "length mismatch"):
            learn_pins(lambda samples: [])
        with self.assertRaisesRegex(ValueError, "missing pulse"):
            learn_pins(lambda samples: [0] * len(samples))
        with self.assertRaisesRegex(ValueError, "multiple levels"):
            learn_pins(lambda samples: [0]*17 + [2, 0, 2] + [0]*(len(samples)-20))


if __name__ == "__main__":
    unittest.main()
