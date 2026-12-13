"""Account for resettable byte-wide experiments without storing raw captures."""
import hashlib
import struct


class BudgetExceeded(RuntimeError):
    pass


class ProbeMeter:
    """One reset per call, one response per sample, bounded before dispatch."""

    def __init__(self, probe, *, max_calls, max_ticks, allowed=None):
        self.probe = probe
        self.max_calls, self.max_ticks = max_calls, max_ticks
        self.allowed = allowed
        self.calls = self.ticks = self.longest = 0
        self.digest = hashlib.sha256()
        self.digest.update(b"aisl.reset-probe.v1\0")

    def __call__(self, bits):
        stimulus = bytes(bits)
        size = len(stimulus)
        if self.calls >= self.max_calls or self.ticks + size > self.max_ticks:
            raise BudgetExceeded("reset or clock budget exhausted")
        self.calls += 1
        self.ticks += size
        self.longest = max(self.longest, size)
        reply = self.probe(list(stimulus))
        if not isinstance(reply, bytes) or len(reply) != size:
            raise ValueError("expected one captured byte per sample")
        if self.allowed is not None and not set(reply) <= self.allowed:
            raise ValueError("unknown output or unexpected lane")
        self.digest.update(struct.pack(">Q", size))
        self.digest.update(stimulus)
        self.digest.update(reply)
        return reply

    def report(self):
        return dict(calls=self.calls, ticks=self.ticks, longest=self.longest,
                    sha256=self.digest.hexdigest())
