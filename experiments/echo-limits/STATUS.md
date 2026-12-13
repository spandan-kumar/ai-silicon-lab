# Echo Limits · 20 attempts to fool a protocol learner

**Eight stateful or width-dependent devices recovered, eleven refused, one silently wrong.** The surviving failure matters. A learner that sees no difference between a simple device and a device with a hidden initialization sequence will confidently build the simple one. Supply real startup and mode-changing workloads alongside synthetic challenges.

[Run record](records/result.json) · [Evidence](evidence/) · [Learner](../../workspace/echo-limits/infer/) · [Preflight for the competition chip](https://github.com/spandan-kumar/tt-loom/blob/cbe1b7e98482126e01113c5c9a5567b3dbee0256/tools/teach.py)

## Scorecard

Two teams built ten [memory](../../workspace/echo-limits/memory/) and ten [timing](../../workspace/echo-limits/timing/) devices to violate the assumptions of the [frozen Echo learner](https://github.com/spandan-kumar/tt-loom/blob/b31ac9984f275ce9e78f2ae002983ae9719adccc/tools/learn.py). This deliberately hostile sample cannot estimate the error rate in the field.

| Method | Equivalent | Explicit refusal or contradiction | Silent wrong answer |
|---|---:|---:|---:|
| Original Echo | 0 | 3 | 17 |
| Same model plus frozen checks | 0 | 19 | 1 |
| Eight-state learner plus checks | 7 | 12 | 1 |
| Transcript audit and refinement plus checks | 8 | 11 | 1 |

Original training consumed 4,191 resets and 1,105,077 clocks. Its challenge added 2,005 resets and 7,435,515 clocks, including reduction. The final research learner used 88,703 training resets and 29,196,855 clocks plus 4,381 validation resets and 18,275,998 clocks. All totals cover the twenty attacks only. Each research meter stops at 30,000 resets or 20 million clocks **per device per phase**. The competition preflight has one shared budget and uses the original two-state learner.

### What went wrong

- **Collision at tick 51.** Eight high clocks, two low clocks, then 25 high clocks. A slow reply and a fast reply coincide. Echo merges them into a high on bit 1. The target toggles twice and stays low. The reducer isolated those two pulses from an ordered-pair tour. All ten timing attacks were eventually refused, including the split-pulse device that already failed training.
- **Learning from a failure.** The initial extended model for memory-address had one state. A general test reduced the failure to widths 49, 30, 5, separated by 64 low clocks. The same widths still failed at settled spacing. Feeding them back separated three states. The independent witness used different widths. The eight recovered targets were bank, octave, pair, stack, parity, octet, triplet and address. History needed more than eight states and was refused.
- **The escape.** Memory-prefix responds differently only after a specific seven-width key. There are 3,938,980,639,167 possible seven-width words. Both implementations ran the wrong one-state conjecture faithfully and failed the held-out trace. This error is required in the checkpoint. No evaluation witness was fed back to improve the score.
- **An internal learner bug.** A separate seven-state control exposed a forgotten bisection probe. Full replay promoted its disagreeing suffix to a discriminator and recovered all seven states without teacher internals. See [regression details](../../workspace/echo-limits/infer/README.md).

### Evidence boundaries

The original pin challenge was committed at b05b496 before opening either device pack. The first learner and device sources were locked at 8c45cb1. The refinement loop and hardware were developed after examining initial results. These latter results measure engineering progress on known tests. The experiment used separate agent instructions in a shared directory, without a security boundary. The grader uses the held-out witnesses only after discovery. A generated query may independently contain a witness sequence.

For each accepted memory model, the auditor traverses the reachable product from both resets. It compares mask, delay and duration for every width from 1 to 63 on every reachable pair. Equality extends to any legal pulse stream for these teachers because both sides schedule by OR, without cancellation or gap dependence. This proof applies to those finite models. Hardware replay uses selected waveforms. The analog front end, jitter and physical timing are outside this study.

## Hardware tradeoff

| Standalone scheduler | Host commands | Typical mapped cell area | Captured clocks per backend |
|---|---:|---:|---:|
| Original Ribbon | 24 | 21,691 µm² | Area reference only |
| [Expanded](../../workspace/echo-limits/expanded/) | 194 | 99,790 µm² | 134,261 |
| [Packed](../../workspace/echo-limits/packed/) | 56 | 38,759 µm² | 120,556 |

Packed replaces the 64-transition matrix with sixteen shared slots and a base offset per state. Its seven ordered predicates can express thresholds, exact widths and odd parity. It saves 61.2% of the expanded design's mapped cell area. Both executed all eight recovered memory models. A dense 8×8 control fit only Expanded. A nine-symbol control fit neither. A two-state control fit both and compressed back into Echo's original image. No change to the competition RTL was made.

Each load checks the acknowledgment, output enables and every sampled output byte. Three traces per accepted model include the witness, a mixed workload and dense traffic. The two backends agreed across 63 loads and 254,817 samples each, including the expected failure on each design. Synthesis used the [hash-pinned CMOS5L library](../../tools/ihp_map.py). These figures exclude routing, pad logic and the rest of Loom. No claim of novelty or chip timing closure. [Prior work](prior.json) and [campaign receipts](evidence/receipts.json) are retained.

## Reproduce from the lab root

Python 3.9+ can validate the retained captures offline. The second group also needs Icarus. The live adapter resets actual Verilog models on every query and checks the full transcript digests against the software teachers. The bank is recovered in three states and the collision device is refused. The first adapter prototype blocked when simultaneous long writes filled both pipes. The checked-in adapter drains the simulator while sending data.

```sh
./tools/experiment validate-run experiments/echo-limits/records/result.json --verify-evidence
python3 workspace/echo-limits/verify.py
python3 -m unittest discover -s workspace/echo-limits -p test_checkpoint.py
python3 -m unittest discover -s workspace/echo-limits/infer

python3 workspace/echo-limits/rescan.py --rtl
python3 workspace/echo-limits/live.py
```

With a local tt-loom clone containing cbe1b7e, run `python3 workspace/echo-limits/host_check.py ../loom`. The published preflight withheld commands for 19 devices and emitted the single wrong program on memory-prefix. This comparison also checks reset counts and sampled clock budgets.

Rebuild the complete campaign with Yosys, Icarus and the pinned PDK download. The review date reproduces this historical checkpoint. Use a new review for new claims.

```sh
python3 tools/campaign.py run --recipe experiments/echo-limits/recipe.json \
  --record experiments/echo-limits/records/attempt.json \
  --run-dir runs/limits-replay --as-of 2026-12-13
```
