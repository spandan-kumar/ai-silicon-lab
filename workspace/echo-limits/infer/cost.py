#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reproducible probe counts and a silent negative control on local teachers."""
import json

from audit import refine
from test_audit import midpoint_teacher
from test_machine import counter, fit, keyhole, random_machine, witness


def report(label, teacher):
    m, guess, word = fit(teacher)
    item = dict(name=label, states=len(teacher), recovered=len(guess),
                queries=m.queries, pulses=m.pulses, longest=m.longest,
                witness=word)
    if word:
        # Local positive controls can use an independent product to drive
        # refinement. The midpoint case receives no product information.
        use_product = label != "midpoint"
        recovered = refine(m, [word] if use_product else [])
        item["uses_product_for_refinement"] = use_product
        item.update(additional_queries=m.queries-item["queries"],
                    additional_pulses=m.pulses-item["pulses"],
                    refined_states=len(recovered),
                    refined_witness=witness(teacher, recovered))
    print(json.dumps(item, sort_keys=True))


if __name__ == "__main__":
    report("midpoint", midpoint_teacher())
    report("fully-visible", counter(8, visible=True))
    report("counter", counter(8))
    report("singleton", keyhole([47] * 8))
    report("ramp", keyhole(list(range(38, 46))))
    report("dense", random_machine(8, 800))
    report("hidden-key", keyhole([12, 49, 5, 42, 19, 41, 33, 7]))
