# Running competing chip experiments

Start with `./tools/doctor`, `./tools/experiment list` and the selected PLAN. The doctor adds C++17 when CXXFLAGS lacks a dialect. It runs the unchanged protected status tool. A new Git clone may report missing filesystem flags. Verify with `python3 tools/verify_trusted.py --json` before using the repository's existing protection procedure. The protocol experiment never uses the Doom judge.

## What moved between branches

The base is main at 69e0cda, with the trusted manifest verifier, strict JSON and file-backed evidence validation. [The simulator branch](https://github.com/spandan-kumar/ai-silicon-lab/tree/f0f124053d7cd59223aa64caf82e96c42aad6805/workspace/physical/orangecrab) separates a routed FPGA from observed execution. We keep that distinction for ASIC results. [The crypto research branch](https://github.com/spandan-kumar/ai-silicon-lab/tree/43c276442153e310e1292ce92a479971c36ff98d/tools) supplied the campaign supervisor and its recovery tests. The GF(16) status renderer and mathematical assumptions remain specific to that branch. This port uses main's JSON parser, rejects ambiguous duplicate keys and malformed provenance, and tests registry extension without assuming exactly two experiments.

## Start a new campaign

1. Register an experiment and commit a falsifiable contract, an independent oracle and a short prior-art ledger. Separate host setup from work done in hardware. Agree on pin timing before writing competing RTL.
2. Give each agent a separate source directory and a peer challenge directory. Keep the shared runner and final auditor outside their ownership. Both opponents should see identical stimulus. Reject X values and unknown output enables, retain failures and test fault sensitivity with explicit mutants. Document the exact scope and limitations of proofs.
3. Implement and commit the candidates, observers and audit first. Record this commit in a validated run record, with source and goal hashes, model alias, division of labor and explicitly unavailable telemetry. Pin executed inputs in a new recipe. [Protocol Forge](../experiments/protocol-forge/recipe.json) is a complete example.
4. Use the same command to resume after a failure. Use another directory for a new recipe or changed source. Never overwrite receipts or infer success from an old process ID. Keep original runs for comparison.
5. Run status before using a result. Inspect every measurement and support it with committed evidence or a verified archival restore. Rebuild from clean sources before promoting a design. Keep branch-specific experiments separate through sign-off.

```sh
python3 tools/campaign.py run --recipe experiments/protocol-forge/recipe.json \
  --record experiments/protocol-forge/records/attempt.json \
  --run-dir runs/my-replay --as-of 2026-12-13
experiments/protocol-forge/run status my-replay
```

The date above reproduces an existing checkpoint. Refresh the claim-specific prior-art review and use an accurate date for new campaigns. The runner verifies structure and hashes. It cannot judge the quality of a literature review or prove a claim beyond the independent audit.

## Reusable tools

* `tools/campaign.py` executes trusted argument vectors. Each stage has a fresh numbered directory, stdout, stderr, timings, observed status and checked outputs. A lock prevents two supervisors. Existing results are rehashed. A final audit must explicitly return JSON status pass. Failed and interrupted attempts remain available. The supervisor does not sandbox commands. Review recipes, run unfamiliar code in isolation and never include secrets.
* `python3 tools/ihp_map.py --top candidate --out runs/map workspace/protocol-forge/ribbon/candidate.v` maps self-contained Verilog through Yosys and ABC. It downloads three content-checked CMOS5L files from the pinned IHP revision on first use. Examine map.log for warnings, and cells.v for functional simulation. It is not a timing or physical sign-off tool.
* `tools/shrink_trace.py` removes chunks of a failing event stream, then single events until none can be deleted while reproducing the failure. Use a predicate that accepts only the targeted failure type. The result is deletion-minimal, with no claim of a globally shortest witness.
* `workspace/protocol-forge/portable.py` demonstrates a domain-specific trace exporter and offline rechecker. Port the mechanism, not the particular pin oracle, to other workloads.

Run `python3 -m unittest discover -s tools -p 'test_*.py' -v` for supervisor, failure, restart, tamper, interruption and validator controls. Reused scripts and run receipts detect accidental corruption. No cryptographic trust is claimed against an actor able to rewrite source and evidence together.

## Budgeting a black-box probe

Use [ProbeMeter](probe_meter.py) around any resettable byte-wide simulator. Give discovery and validation separate meters and save both reports. Pass a list of byte values to the wrapper. The reset callback must return one byte per clock. Every call starts fresh.

```python
from probe_meter import ProbeMeter, BudgetExceeded
capture = ProbeMeter(my_reset_callback, max_calls=1000, max_ticks=500000, allowed={0,2,4,6})
try:
    answer = capture([0,1,0,0])
except BudgetExceeded:
    outcome = "inconclusive"
print(capture.report())
```

Budget is checked before invoking the target. Malformed replies consume budget. The digest starts with the NUL-terminated ASCII domain aisl.reset-probe.v1. Each valid capture appends the unsigned 64-bit big-endian length, stimulus and response. The length preserves reset boundaries. A digest detects drift when repeating observations. Save failing samples and replayable inputs separately. [Echo Limits](../experiments/echo-limits/STATUS.md) includes a live Verilog adapter and corruption controls.
