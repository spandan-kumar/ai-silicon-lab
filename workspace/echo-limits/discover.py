"""Pin-only experiments. Training and validation never receive teacher metadata."""
from pathlib import Path
import sys
import json

HERE = Path(__file__).resolve().parent
FORGE = HERE.parent / "protocol-forge"
sys.path[:0] = [str(HERE.parents[1]/"tools"), str(FORGE/"learner")]
import learn
import guard
from probe_meter import ProbeMeter, BudgetExceeded
from infer.machine import Learner


def meter(probe):
    return ProbeMeter(probe, max_calls=30000, max_ticks=20000000, allowed={0,2,4,6})


def fit(probe, legacy=False):
    train, test = meter(probe), meter(probe)
    data = {}
    try:
        if legacy:
            rows = guard.expand(learn.learn_pins(train))
        else:
            learner = Learner(guard.settled(train))
            rows = learner.learn()
        data.update(rows=rows, states=len(rows), symbols=len({tuple(map(tuple, c)) for c in zip(*rows)}))
        failure = guard.check(test, rows)
        if failure:
            data.update(status="contradiction", failure=failure)
        else:
            try:
                data.update(echo=guard.compress(rows))
            except ValueError:
                pass
            data.update(status="finite-pass")
    except ValueError as err:
        data.update(status="rejected", error=str(err))
    except BudgetExceeded as err:
        data.update(status="inconclusive", error=str(err))
    data.update(training=train.report(), validation=test.report())
    return data


def run(cases):
    return {name: dict(original=fit(probe, True), extended=fit(probe))
            for name, probe, _ in cases}


def guarded(probe):
    """Promote only after auditing training and re-running all pin challenges.

    If a pin counterexample also fails with settled gaps, use the same widths
    to refine. A timing-only discrepancy cannot justify another width state.
    """
    from infer.audit import refine
    train, test = meter(probe), meter(probe)
    learner = Learner(guard.settled(train))
    data = {"rounds": []}
    extra = []
    try:
        for _ in range(8):
            rows = refine(learner, extra)
            failure = guard.check(test, rows)
            data["rounds"].append(dict(states=len(rows), failure=failure))
            if not failure:
                data.update(status="finite-pass", rows=rows, states=len(rows),
                            symbols=len({tuple(map(tuple, c)) for c in zip(*rows)}))
                try:
                    data.update(echo=guard.compress(rows))
                except ValueError:
                    pass
                break
            widths = [w for w, gap in failure["events"]]
            quiet = [(w, 64) for w in widths]
            if not widths or not guard.diff(test, rows, quiet):
                data.update(status="contradiction")
                break
            answer = guard.settled(train)(widths)
            state = 0
            for width, got in zip(widths, answer):
                state, *want = rows[state][width-1]
                if got != want:
                    extra = [widths]
                    break
            else:
                data.update(status="contradiction")
                break
        else:
            data.update(status="inconclusive")
    except ValueError as err:
        data.update(status="rejected", error=str(err))
    except BudgetExceeded as err:
        data.update(status="inconclusive", error=str(err))
    data.update(training=train.report(), validation=test.report())
    return data


if __name__ == "__main__":
    from memory import devices as memory
    from timing import devices as timing
    result = run([*memory.cases(), *timing.cases()])
    Path(sys.argv[1]).write_text(json.dumps(result,sort_keys=True))
    for name, versions in result.items():
        print(name, [(v["status"],v.get("states"),v.get("failure",{}).get("phase"),
                      v["training"]["calls"]) for v in versions.values()])
