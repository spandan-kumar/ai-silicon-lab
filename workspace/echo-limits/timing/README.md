# Timing red team

These are synthetic synchronous targets for Echo Limits revision 1. They reset for each call. Each machine reads one binary sample per clock and emits an output byte on that clock. The files in this directory include evaluation witnesses. Freeze the discovery suite independently before opening them.

## Reproduce

Run from this directory. Set LOOM to a checkout with the frozen baseline commit. The defaults assume the sibling layout used during development.

```sh
LOOM=${LOOM:-../../../../loom}
mkdir -p build
git -C "$LOOM" show b31ac9984f275ce9e78f2ae002983ae9719adccc:tools/learn.py > build/learn.py
verilator --lint-only -Wall adversary.v
python3 verify.py build/learn.py
```

The verifier pins the baseline module by SHA-256 and exercises it through its pin callback. It independently constructs predicted pin-high sample sets from its recovered rows. On each witness every truncated prefix must also match a fresh reset run on that prefix. This finite test can reveal state leakage or lookahead. It cannot prove causality for all inputs. The Python probe updates its counters and output queues solely from current or earlier ticks.

## Failure mechanisms

Nine machines train successfully under frozen v1 and disagree on held-out traces. One malformed settled response triggers a training rejection. Tick numbers count from zero including twelve leading idle samples.

| Device | Mechanism | First mismatch | Predicted → observed |
|---|---|---:|---|
| debounce | Require a low interval of four clocks before rearming | 25 | 2 → 0 |
| busy | Ignore requests while an earlier response is pending or active | 29 | 4 → 0 |
| restart | Replace the previous pulse with a new delayed pulse | 19 | 2 → 0 |
| blank | Mute the response while the input is high | 20 | 4 → 0 |
| lease | Expire the alternating bank after 97 idle clocks | 120 | 4 → 2 |
| watchdog | Emit a second-channel alarm after 90 idle clocks | 102 | 0 → 4 |
| priority | Suppress channel B while channel A is active | 28 | 6 → 2 |
| parity | Simultaneous toggles on one channel cancel in pairs | 44 | 2 → 0 |
| train | Exhaust three credits without a 16-clock refill interval | 46 | 2 → 4 |
| doublet | Two separate one-clock replies to a single request | rejected | multiple levels |

## Why the parity case is evasive

Widths below 25 use a 31-clock delay. All larger widths use a four-clock delay. Each event makes a one-clock strobe. The target combines strobes by parity. Echo combines them by OR. For a discrepancy, a slow strobe and a fast strobe must land on the same sample. Their falling edges must be 27 samples apart. A fast request consumes at least 25 high clocks and requires two preceding low clocks. Therefore only a slow request followed immediately by exactly two low clocks and exactly 25 high clocks can collide. Testing every isolated width, every state transition at long gaps, or a dense stream of one-clock pulses misses this discrepancy.

The Verilog target uses two independent shift registers with an XOR readout. Its Python counterpart schedules toggles into one integer using future bit positions. An Icarus simulation compared 1,552 full traces, 332,423 pin samples, using 1,512 two-request combinations and 40 seeded 100-request bursts. All samples matched. This is a simulation-only adversary, with no analog or physical timing model.
