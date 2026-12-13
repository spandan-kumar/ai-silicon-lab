# Ledger

A programmable falling-edge classifier turns each input event into a delayed launch. Each transition row keeps its own short history and consumes one selected age. Different rows can launch simultaneously, even when later events respond first. A row's duration is constant while the machine runs. The newest launch therefore expires at least as late as any previous launch of that same row. One retriggerable down-counter per row represents its entire active set. The output ORs all live rows by mask.

## External clock accounting

If the pin first reads low on rising edge F, the two synchronizer flops expose that low to the width comparator on F+2. The selected row enters slot zero on F+3, committing its successor state. Even a one-clock pulse following a two-clock gap cannot need the new state before F+5. At F+4 a zero-offset launch takes effect on the registered pins. The selected offset is delay minus four, in the range 0 through 27. The registered residual is duration minus one. Retrying a launch on the expiry boundary cannot create an intermediate low sample.

Each history shifts 32 bits to allow every possible 5-bit tap address. No explicit history reset mux is needed. Accepting a new chunk locks command acceptance for one following clock. The 21 chunks alone span at least 41 clock edges, and every edge while stopped inserts a zero in each history. No output can be enabled before all old bits have shifted out. Each accepted legal load thus overwrites both the configuration and all histories. Widths beyond the contract's 63 clocks, including a high that would wrap the six-bit width counter, are unsupported.

## Programming

Hold the seven payload bits until acknowledgment. The command stream is clear (0x40), 21 unsigned six-bit chunks most significant first, then start (0x41). Status below the acknowledgment has running in bit 6 and accepted chunk count in bits 4 through 0. During execution only clear has an effect.

The 122-bit image discards four leading zero padding bits. Three 6-bit cuts occupy bits 0 through 17 in ascending order. For row i, starting at bit 18+13i, the fields from low to high are duration−1 (5 bits), delay−4 (5), mask (2) and next state (1). The compiler checks ranges and order. The chip assumes a well-formed program.

## Reproduce the challenge

Run from this directory. Commands below were run locally with Icarus 13, Verilator 5.050 and Yosys 0.68+post.

```sh
verilator --lint-only -Wall candidate.v
iverilog -g2012 -s candidate -tnull candidate.v
python3 ../arena.py ribbon ledger --count 8
python3 ../arena.py ribbon ledger --count 32 --seed 738
python3 peer_check.py
python3 interval_check.py
```

With the seven peer challenges present at this checkpoint the two simulation runs matched 42,736 samples (15 cases) and 157,064 samples (39 cases) per design. Those totals overlap on peer challenges. Neither actual design failed. The four traces in ../attacks/ledger.py target horizon truncation, stale output after wrap, exact one-clock gaps, same-lane and opposite-lane overlap, and seven coincident starts with different expirations. The test `peer_check.py` compiled eight temporary altered versions of Ribbon. All eight caused pin differences on the first trace. The mutation count is specific to these targeted defects.

The mathematical miter in interval.v compares two ways to decide whether one row drives one lane now. For arbitrary 58-bit firing history, Ribbon contributes iff a firing lies in the age interval [offset, offset+duration). The Ledger kernel examines the last 31 delayed launches oldest first, starting with any residual between zero and 30. No earlier residual can survive all 31 cycles. Neither formula assumes a minimum event gap. Yosys SAT proved equality for all 28 offsets and 31 durations. A negative control with one extra clock on reload produced a counterexample. The proof compares equations. It does not establish the correctness of the compilers, classifiers, host protocol, reset sequencing or full RTL. The simulation checks those paths over concrete traces.

A separate typical-corner IHP CMOS5L mapping measured 30,865.7412 µm² before routing using Yosys `synth -top candidate -flatten -noabc`, `dfflibmap`, `abc`, `clean` and `stat` with the same Liberty file as Loom. No placed-and-routed timing or board claim follows from this result.
