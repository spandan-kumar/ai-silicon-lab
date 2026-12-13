"""Independent evaluation. Product traversal may inspect the teacher only here."""
from collections import Counter, deque
from random import Random
from discover import guard, fit, guarded, HERE
from memory import devices as memory
from timing import devices as timing


def controls():
    def toggle(s, w):
        return s ^ int(w <= 19), 1+s, 4 if w <= 37 else 31, 1 if w <= 54 else 31

    def ring(s, w):
        return (s+1)%8, 1+(s%3), 4 + ((w-1)%8), s+1

    def wide(s, w):
        return 0, 1, 4+(w%9), 1

    return {"control-toggle": toggle, "control-ring": ring, "control-wide": wide}


def devices():
    for name, probe, witness in memory.cases():
        yield name, probe, witness, memory.DEVICES[name][0]
    for name, probe, witness in timing.cases():
        yield name, probe, witness, None
    for name, step in controls().items():
        yield name, memory._probe(step), [(w, 2) for w in range(1,64)], step


def product(step, rows):
    """BFS from both reset states. Return shortest discrepant width word."""
    todo = deque([(0, 0, [])])
    seen = {(0, 0)}
    while todo:
        a, b, word = todo.popleft()
        for w in range(1, 64):
            x, *target = step(a, w)
            y, *pred = rows[b][w-1]
            if target != pred:
                return dict(difference=word+[w])
            if (x, y) not in seen:
                seen.add((x, y))
                todo.append((x, y, word+[w]))
    return dict(pairs=len(seen), transitions=63*len(seen))


def evaluate(record, probe, witness, step):
    if "rows" not in record:
        return record["status"]
    rows = record["rows"]
    wrong = guard.diff(probe, rows, witness)
    record["witness_error"] = wrong
    if step:
        proof = product(step, rows)
        record["product"] = proof
        if wrong and "difference" not in proof:
            raise AssertionError("pin and product oracles disagree")
        wrong = wrong or proof.get("difference")
    if record["status"] != "finite-pass":
        return record["status"]
    if wrong:
        return "miss"
    return "equivalent" if step else "unrefuted"


def discover():
    # Seal the hypotheses for all teachers before scoring any witnesses.
    return {name: {"original": fit(probe, True), "extended": fit(probe),
                   "refined": guarded(probe)}
            for name, probe, _, _ in devices()}


def score(records):
    counts = {key:Counter() for key in ("original","extended","refined")}
    for name, probe, witness, step in devices():
        for key, record in records[name].items():
            verdict = evaluate(record, probe, witness, step)
            record["verdict"] = verdict
            if not name.startswith("control-"):
                counts[key][verdict] += 1
                if key == "original" and "rows" in record and not record["witness_error"]:
                    raise AssertionError("expected baseline falsification on "+name)
            elif verdict != "equivalent" and (key != "original" or name == "control-toggle"):
                raise AssertionError((name, key, verdict))
    return counts


def vectors(name, witness):
    rng = Random("echo.r1."+name)
    yield witness
    yield [(rng.randint(1, 63), rng.choice([2, 2, 3, 10, 67, 137])) for _ in range(128)]
    yield [(w, 2) for w in range(1,64)] + [(1,2)]*64


if __name__ == "__main__":
    import json, sys
    result = discover()
    print(score(result))
    (HERE/sys.argv[1]).write_text(json.dumps(result, sort_keys=True))
