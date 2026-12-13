# Echo limits · memory team

This directory contains held-out challenge data. Freeze the discovery policy and its budgets before opening the devices or comparing the results. This study evaluates the original learner only.

Run from this directory with a local tt-loom clone that contains b31ac99. The script reads the pinned learner with git show and verifies its SHA-256. It never checks out or modifies that clone.

```sh
mkdir -p build
python3 study.py ../../../../loom > build/result.json
python3 study.py ../../../../loom > build/replay.json
cmp build/result.json build/replay.json
verilator --lint-only -Wall adversary.v
yosys -p 'read_verilog adversary.v; synth -top adversary; check -assert'
```

## Scope

Each teacher resets to zero on every call. Only the length of a completed high pulse advances its internal state. All replies use legal Echo masks, delays and durations. The implementation appends to an OR schedule on each sampled falling edge. Tests truncate every evaluation trace at every earlier tick and compare all prefixes to detect dependence on the future. Witnesses have 64 quiet clocks after each pulse. No witness relies on ambiguous overlapping responses.

The study asks the unmodified v1 learner for a table. On acceptance it replays **all** training queries through that table and checks exact pin agreement. Then it checks disagreement on a held-out word. An independent breadth-first traversal of the finite teacher × inferred table finds the fewest input pulses needed to expose an output discrepancy under settled observation. Each accepted case's provided witness achieves that minimum. Prefix lengths are measured in symbols, independently of total elapsed clocks. Separate partition refinement over all 63 widths counts the reachable, behaviorally distinct teacher states. These white-box audits are evaluation only.

## Baseline observations

The two runs produced byte-identical JSON, SHA-256 `8e5670e13f006ea6b3144dd156afd69239cd47c657ed6d2090b66276e69f2cf5`. V1 issued 2,096 queries spanning 552,642 clocks. It rejected two devices and silently accepted the other eight. These handpicked devices were designed to falsify assumptions. The fraction is specific to this suite and does not estimate field prevalence.

| Device suffix | States | First distinguishing length | Mechanism |
|---|---:|---:|---|
| bank | 3 | 3 | Third bank aliases the reset bank on the discriminator width |
| octave | 8 | 8 | Every eighth acknowledgment holds for one extra tick |
| pair | 2 | 2 | Two isolated width values require four cuts across both states |
| stack | 4 | 4 | Saturating credit counter changes the reply at capacity |
| parity | 8 | 4 | The oldest of three parity bits advances a reply by one clock |
| octet | 1 | rejected | Five immediately visible delay classes |
| triplet | 3 | rejected | Three distinct replies on one repeated symbol |
| history | 16 | 16 | Counter rollover visible only on a status request |
| prefix | 8 | 8 | A seven-symbol prefix switches a persistent address page |
| address | 3 | 3 | A descending three-class command changes the last reply |

Bank is the subtle case. V1 identifies two distinct states, then appends a fixed discriminator to learn successor states. A third state can match the first on that discriminator while disagreeing on another width. The resulting two-state table passes every training query. Neither the full set of one-symbol responses nor successful replay on the training corpus establishes that two states suffice.

Prefix illustrates a different blind spot. Until the exact prefix occurs, **every** response matches a constant device. An eight-state capacity bound alone gives no practical guarantee that a short query campaign will discover that page. History exceeds even the new eight-state target. A missed detection on either should be retained as a result.

## RTL twin

The bank teacher has a second implementation in adversary.v. It rotates a one-hot state and ORs three history taps per lane. The Python model instead uses an integer modulo counter and schedules future pin values. The simulation compares all 126 original training words, the witness, 64 seeded random words with variable gaps, and four reset stress probes, including resets before pending events mature. All 195 queries and 89,294 sampled clocks matched with Icarus 13.0. Verilator 5.050 reported no lint defects and Yosys 0.68+post reported zero structural problems. These are discrete simulation results.
