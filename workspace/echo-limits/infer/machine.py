# SPDX-License-Identifier: MIT
"""Reset-query learning for deterministic width-response machines, Echo Limits v1.

A conjecture fits observed words. Sparse long-word discovery is *not* an
equivalence oracle. Run an independent checker before using the table.
"""

WIDTHS = range(1, 64)


def _frontier():
    """Equal, adjacent, extreme, ramp and alternating words from reset."""
    for w in WIDTHS:
        yield (w,) * 8
    for w in WIDTHS:
        for step in (1, -1):
            yield tuple(1 + (w - 1 + step*i) % 63 for i in range(8))
        for v in sorted({1, 63, w - 1, w + 1, 64 - w} - {0, w, 64}):
            yield (w, v) * 4
            yield (w, w, v, w, v, v, w, v)
    for x in WIDTHS:
        for y in WIDTHS:
            yield x, y


def _check(response, n):
    if not isinstance(response, (list, tuple)) or len(response) != n:
        raise ValueError("expected one settled response per width")
    for out in response:
        if (not isinstance(out, (list, tuple)) or len(out) != 3
                or any(type(v) is not int for v in out)
                or not (1 <= out[0] <= 3 and 4 <= out[1] <= 31 and 1 <= out[2] <= 31)):
            raise ValueError(f"invalid pulse response {out!r}")
    return tuple(map(tuple, response))


class Learner:
    """One session for a single teacher, including optional independent refinement."""

    def __init__(self, query, max_states=8):
        if type(max_states) is not int or not 1 <= max_states <= 8:
            raise ValueError("max_states must be an integer from 1 through 8")
        self._query = query
        self._limit = max_states
        self._seen = {}
        self._access = [()]
        self._suffixes = []
        self._tests = {}
        self.queries = self.pulses = self.longest = 0

    def _ask(self, word):
        if word not in self._seen:
            response = _check(self._query(list(word)), len(word))
            self.queries += 1
            self.pulses += len(word)
            self.longest = max(self.longest, len(word))
            for end in range(1, len(word)+1):
                if self._seen.setdefault(word[:end], response[:end]) != response[:end]:
                    raise ValueError(f"contradictory observations after reset at {word[:end]}")
        return self._seen[word]

    def _signature(self, prefix):
        return tuple(self._ask(prefix + d)[len(prefix):] for d in self._suffixes)

    def _close(self):
        # Append a new representative only when its observations separate it
        # from every known representative. Every prefix of an access is known.
        indices = {self._signature(a): i for i, a in enumerate(self._access)}
        rows = []
        for a in self._access:  # intentional growth during iteration
            row = []
            for w in WIDTHS:
                edge = a + (w,)
                sig = self._signature(edge)
                if sig not in indices:
                    if len(indices) >= self._limit:
                        raise ValueError(f"state bound {self._limit} exceeded at {edge}")
                    indices[sig] = len(self._access)
                    self._access.append(edge)
                row.append([indices[sig], *self._ask(edge)[-1]])
            rows.append(row)
        return rows

    def _split(self, rows, state, word):
        """Return a distinguishing suffix on first mismatch, or None."""
        answer = self._ask(self._access[state] + word)[len(self._access[state]):]
        path = [state]
        for j, w in enumerate(word):
            edge = rows[path[-1]][w-1]
            if tuple(edge[1:]) != answer[j]:
                # For i=0, the last output of access(path[i]) + word[i:j+1]
                # is the teacher's. For i=j it is the conjecture's. Bisect
                # between differing outputs, with no monotonicity assumption.
                left, right, observed = 0, j, answer[j]
                while right - left > 1:
                    mid = (left + right) // 2
                    last = self._ask(self._access[path[mid]] + word[mid:j+1])[-1]
                    if last == observed:
                        left = mid
                    else:
                        right = mid
                suffix = word[right:j+1]
                if j == 0 or suffix in self._suffixes:
                    raise ValueError("inconsistent transition observations")
                return suffix
            path.append(edge[0])
        return None

    def _search(self, rows):
        # Verify the suffix predictions first. This also audits transition
        # classification calls because successor signatures match by closure.
        for state in range(len(rows)):
            for suffix in self._suffixes:
                mismatch = self._split(rows, state, suffix)
                if mismatch:
                    return mismatch
        # Replay prior tests. A split can change a previously correct answer.
        for state, word in self._tests:
            mismatch = self._split(rows, state, word)
            if mismatch:
                return mismatch
        # Test every non-reset access with a short per-width memory probe.
        for state in range(1, len(rows)):
            for w in WIDTHS:
                word = (w,) * 8
                if (state, word) not in self._tests:
                    self._tests[state, word] = None
                    mismatch = self._split(rows, state, word)
                    if mismatch:
                        return mismatch
        for word in _frontier():
            if (0, word) not in self._tests:
                self._tests[0, word] = None
                mismatch = self._split(rows, 0, word)
                if mismatch:
                    return mismatch
        return None

    def learn(self, counterexamples=()):
        """Return rows[state][width-1] = [successor, mask, delay, duration].

        Additional independently discovered words are queried from reset.
        Never use an evaluation witness to train a scored hypothesis.
        """
        for widths in counterexamples:
            word = tuple(widths)
            if not word or any(type(w) is not int or w not in WIDTHS for w in word):
                raise ValueError("counterexample must be a nonempty word over 1..63")
            self._tests[0, word] = None
        while True:
            rows = self._close()
            suffix = self._search(rows)
            if suffix is None:
                return rows
            self._suffixes.append(suffix)


def learn(query, max_states=8, *, counterexamples=()):
    """Infer a fresh settled-symbol conjecture. See Learner for refinement."""
    return Learner(query, max_states).learn(counterexamples)
