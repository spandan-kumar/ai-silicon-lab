"""Recompute the public checkpoint from captured programs and output samples."""
import gzip
import json
from score import devices, score, vectors, guard
from replay import compile_cases, CHIPS, HERE
from discover import FORGE


def require(value, reason):
    if not value:
        raise ValueError(reason)


def audit(records, rtl, cells, mapping):
    require(set(records)=={name for name,*_ in devices()}, "device set changed")
    counts = score(records)
    expected = {
        "original": dict(contradiction=16, rejected=3, miss=1),
        "extended": dict(contradiction=11, rejected=1, equivalent=7, miss=1),
        "refined": dict(contradiction=9, rejected=2, equivalent=8, miss=1),
    }
    require(counts==expected, "unexpected score")
    for name, probe, witness, step in devices():
        item = records[name]
        for version, result in item.items():
            require((result["verdict"]=="miss") == (name=="memory-prefix"), name)
            if "echo" in result:
                require(result["status"]=="finite-pass", "attempted unsafe load")
                if step and result["verdict"]=="equivalent":
                    from score import product
                    require("difference" not in product(step,guard.expand(result["echo"])), "bad reduction")
            failures = [result.get("failure")] + [r["failure"] for r in result.get("rounds",[])]
            for failure in filter(None,failures):
                if version=="refined":
                    continue  # earlier round tables aren't final conjectures
                events = failure["events"]
                actual = guard.diff(probe,result["rows"],events)
                require(actual and all(actual[k]==failure[k] for k in actual), "counterexample lost")
                for i in range(len(events)):
                    if len(events)>1:
                        require(guard.diff(probe,result["rows"],events[:i]+events[i+1:]) is None,
                                "reducible failure")
    require(rtl==cells and set(rtl)==set(CHIPS), "RTL/cell disagreement")
    totals = {}
    for chip in CHIPS:
        tests = rtl[chip]
        plans = {n:p for n,p,_ in compile_cases(records,chip)}
        require(set(tests)==set(plans), "missing or extra programs")
        ticks = loads = 0
        refused, wrong = [], []
        for name, probe, witness, step in devices():
            if name not in plans:
                continue
            item = tests[name]
            plan = plans[name]
            if isinstance(plan,str):
                require(item==dict(refused=plan), "invalid refusal")
                refused.append(name)
                continue
            require(item["commands"]==plan, "image changed")
            rows = records[name]["refined"]["rows"]
            words = list(vectors(name,witness))
            require(len(words)==len(item["traces"]), "missing vectors")
            for i,(events, trace) in enumerate(zip(words,item["traces"])):
                got = bytes.fromhex(trace["output"])
                require(trace["ticks"]==3*len(plan), "wrong latency")
                require(got==guard.predict(rows,events), "load or waveform mismatch")
                if got!=probe(guard.samples(events)):
                    wrong.append([name,i])
                loads += 1
                ticks += len(got)
        require(wrong==[["memory-prefix",0]], "lost negative control or new wire mismatch")
        require(sorted(refused)==(["control-ring","control-wide"] if chip=="packed" else
                                  ["control-wide"]), "capacity changed")
        totals[chip]=dict(loads=loads, ticks=ticks, refused=sorted(refused), wire_errors=wrong)
    return dict(status="pass", cases=20, controls=3, outcomes=counts, per_backend=totals,
                area_um2={c:mapping[c]["area_um2"] for c in ("ribbon","expanded","packed")})


def saved(name):
    p = HERE.parents[1]/"experiments/echo-limits/evidence"/(name+".json.gz")
    return json.loads(gzip.decompress(p.read_bytes()))


if __name__ == "__main__":
    result = audit(*(saved(n) for n in ("scan","rtl","cells","map")))
    require(result==saved("audit"),"checkpoint mismatch")
    print(json.dumps(result,indent=2))
