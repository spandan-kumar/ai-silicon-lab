# Protocol Forge · 13 December 2026

**Result.** Two programmable schedulers and a pin-only learner passed a local simulation and mapping study. Ribbon was integrated into [Loom Echo](https://github.com/spandan-kumar/tt-loom/tree/competition/echo). Its [physical workflow](https://github.com/spandan-kumar/tt-loom/actions/runs/49101661726) is separate. No claim of novelty, compliant physical interfaces or demonstrated silicon follows from this checkpoint.

## The failure that matters

A six-instruction program on [baseline zero](https://github.com/spandan-kumar/tt-loom/tree/baseline-zero) answers each falling edge four clocks later with a five-clock pulse. It passes the sparse control. Give it two one-clock inputs separated by two low clocks and it is still answering the first when the second arrives.

The reducer cut a twelve-event failure to two events. Counting from zero after eight idle clocks, the falls occur at 9 and 12. The first response covers 13–17, the second 16–20. At **clock 18** the baseline program drives 0 instead of 2. This concerns [one specific program](../../workspace/protocol-forge/zero/compile.py), not the best possible Loom implementation. The original RTL and its MIT license are preserved in zero/ at 2aa19973b5d4165ede327b79b4943e6e405f0ceb.

## Two answers to the same question

| Candidate | How it remembers work | Image | CMOS5L cell estimate |
|---|---|---|---:|
| [Ledger](../../workspace/protocol-forge/ledger) | A history of launches and a retriggerable lifetime per row | 21 chunks | 30,865.74 µm² |
| [Ribbon](../../workspace/protocol-forge/ribbon) | A pair of shifting schedules. Set all future clocks of an interval at once | 22 chunks | 21,691.00 µm² |

The candidate ports, workload, synthesizer and typical library are shared. Ribbon needs one extra programming chunk and maps to about 29.7% less cell area. A longer deadline horizon or cancellation semantics could change that decision. Neither standalone scheduler can run all of Loom's firmware. Echo retains the programmable engines and lets the host substitute Ribbon for A while B keeps working.

## What the tests establish

* [Revision 1](PLAN.md) covers a deterministic two-state machine with three unknown width thresholds. Host learning assumes reset and settled responses. The device runs independently after loading.
* The independent banked [specimen](../../workspace/protocol-forge/specimen/candidate.v) uses an absolute-time interval list. Neither hardware candidate uses that implementation. From 131 reset queries and 27,568 measured pin samples, the learner recovered cuts 5, 12 and 47. Both designs reproduced a previously unused 309-pulse sequence over 7,392 clocks. Two additional transfers used Ledger and Ribbon as each other's teachers. The auditor explores every reachable state pair and width for each inferred table. This is model equivalence within the stated assumptions.
* [Active inference](../../workspace/protocol-forge/learner) combines two possible ordered probes into a three-symbol query. The hard hidden-state case fell from 549 resets to 368. Tests cover the probe construction across 37,820 threshold triples. Access to the target's state or rule bytes is unnecessary.
* Each design saw 48 cases, 4,488 pulses and 184,157 output clocks on RTL and again on functional IHP cells. The first scorer paints the union of all intervals. The [auditor](../../workspace/protocol-forge/audit.py) recovers widths from inputs and integrates signed per-pin changes. The online bench checks enables and rejects unknown outputs. The retained compact traces contain data levels, not raw OE, so offline checks of OE require rerunning the bench.
* The two designers challenged each other's implementations. No unmodified challenger failed. Ledger's tests detected eight deliberately introduced Ribbon errors. Ribbon's tests caught five Ledger errors. These are selected faults, with no claim of general mutation coverage. Separate SAT checks cover the bitmap recurrence and the scheduling equations, with a deliberate late-expiry counterexample. They do not establish whole-chip correctness.
* Ledger and Ribbon were taught four adversarial models in each direction twice. The two outputs matched by SHA-256. [Source review and novelty boundary](prior.json) and [attribution](records/result.json) are part of the checkpoint. The same model family authored both candidates and the checker, so correlated misunderstandings remain possible.

## Verify on another machine

From the repository root, Python 3.9+ is enough to recheck the compact traces and corruption controls. No downloads or other repositories are needed.

```sh
./tools/experiment check
./tools/experiment validate-run experiments/protocol-forge/records/result.json --verify-evidence
python3 workspace/protocol-forge/portable.py
python3 -m unittest discover -s workspace/protocol-forge -p test_audit.py
```

To generate new traces install Icarus Verilog, Verilator and Yosys with ABC. The measured versions were Icarus 13, Verilator 5.050 and Yosys 0.68+post. First use fetches the pinned PDK files. The frozen review date is for this replay only.

```sh
experiments/protocol-forge/run
experiments/protocol-forge/run status
python3 workspace/protocol-forge/teach.py specimen ribbon
python3 workspace/protocol-forge/export.py runs/specimen.json
```

Use [the campaign guide](../../tools/CAMPAIGNS.md) to add candidates. Full working logs stay in ignored runs/. The compact evidence keeps independent traces, inference records, tool outcomes, source identities and stage receipt hashes. It does not contain a GDS. An unexplored failure mode is a device that depends on prior gap length or has a hidden third state. The next useful test is to ask an independent designer to supply off-model peripherals and measure false acceptance before broadening the learner.
