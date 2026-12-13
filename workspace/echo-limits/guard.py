"""Independent finite challenge, fixed before inspecting adversarial devices."""
from random import Random
from shrink_trace import minimize


def samples(events, tail=66):
    bits = [0]*12
    for width, gap in events:
        if not 1 <= width <= 63 or gap < 2:
            raise ValueError("pulse out of bounds")
        bits.extend([1]*width)
        bits.extend([0]*gap)
    return bits + [0]*tail


def predict(rows, events):
    out = bytearray(len(samples(events)))
    pos, state = 12, 0
    for width, gap in events:
        pos += width
        state, mask, delay, duration = rows[state][width-1]
        for i in range(pos + delay, pos + delay + duration):
            out[i] |= mask << 1
        pos += gap
    return bytes(out)


def expand(profile):
    return [[profile["rules"][4*s + sum(c < w for c in profile["cuts"])]
             for w in range(1, 64)] for s in (0, 1)]


def compress(rows):
    if len(rows) not in (1, 2):
        raise ValueError("too many states for Echo")
    cuts = [w for w in range(1, 63) if any(r[w-1] != r[w] for r in rows)]
    if len(cuts) > 3:
        raise ValueError("too many width regions for Echo")
    for w in range(1, 63):
        if len(cuts) == 3:
            break
        if w not in cuts:
            cuts.append(w)
    cuts.sort()
    return dict(cuts=cuts, rules=[rows[s % len(rows)][w-1]
                                  for s in (0, 1) for w in cuts + [63]])


def settled(probe):
    def query(widths):
        bits = samples([(w, 64) for w in widths], tail=0)
        pins = probe(bits)
        if any(pins[:12]):
            raise ValueError("activity before start")
        result, pos = [], 12
        for w in widths:
            if any(pins[pos:pos+w]):
                raise ValueError("activity before fall")
            pos += w
            window = pins[pos:pos+64]
            active = [i for i, v in enumerate(window) if v]
            if not active:
                raise ValueError("missing pulse")
            lo, hi = active[0], active[-1]+1
            if len(set(window[lo:hi])) > 1:
                raise ValueError("fragmented pulse")
            if not (4 <= lo <= 31 and hi-lo <= 31):
                raise ValueError("unsupported pulse timing")
            result.append([window[lo] >> 1, lo, hi-lo])
            pos += 64
        return result
    return query


def challenges():
    yield "idle", []
    widths = list(range(1, 64))
    gaps = [2, 3, 4, 5, 7, 8, 15, 16, 31, 32, 63, 64, 65, 96, 128, 257]
    for w in widths:
        yield "quiet", [(w, 64)]*16
        yield "burst", [(w, 2)]*20
        yield "spacing", [(w, g) for g in gaps]
    for g in range(2, 101):
        yield "pairs", [(1,g),(63,g),(1,g),(1,g),(32,g),(32,g)]
    # Euler tour of the complete directed graph with loops. Every ordered
    # width pair appears, in context. This does not test every starting state.
    rng = Random(0xEC402)
    edges = {w: widths[:] for w in widths}
    for choices in edges.values():
        rng.shuffle(choices)
    stack, path = [1], []
    while stack:
        choices = edges[stack[-1]]
        if choices:
            stack.append(choices.pop())
        else:
            path.append(stack.pop())
    for g in [64, 2]:
        yield "tour", [(w, g) for w in path]
    for i in range(64):
        yield "mixed", [(rng.choice(widths), rng.choice(gaps) if i%2 else rng.randint(2, 150))
                        for _ in range(128)]


def diff(probe, rows, events):
    expected = predict(rows, events)
    actual = probe(samples(events))
    if len(actual) != len(expected):
        raise ValueError("wrong length")
    if expected != actual:
        i = next(i for i, v in enumerate(actual) if v != expected[i])
        return dict(events=events, tick=i, expected=expected[i], actual=actual[i])


def check(probe, rows):
    for i, (phase, events) in enumerate(challenges(), 1):
        fail = diff(probe, rows, events)
        if fail:
            def fails(e):
                return diff(probe, rows, e) is not None
            if events:
                events = minimize(events, fails)
            return dict(phase=phase, trial=i, **diff(probe, rows, events))
    return None
