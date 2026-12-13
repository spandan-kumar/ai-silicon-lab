# Ribbon

Ribbon spends two bits per future clock to make pulse collisions cheap. Positions 0 through 57 describe a moving schedule for two outputs. An incoming interval updates one or both schedules with bitwise OR, regardless of how many pulses already occupy those clocks. No per-event retirement logic or depth test is required.

## Timing

A falling input first sampled low at F passes through two flops. At F+2 the captured width maps to a symbol by comparing against three thresholds. At F+3 the state and symbol select one transition. The state commits before the next legal falling edge can reach that stage. At F+4 the scheduler shifts both bitmaps toward position zero and ORs in a selected range. The first output at position zero is immediately visible after this edge.

The command compiler converts delay and duration into a half-open interval [delay−4, delay−4+duration). Its exclusive end is at most 31−4+31 = 58. That explains why the register only needs 58 positions. Position 57 is the last high clock of the longest, most delayed response.

For any future position i, a bit remains high exactly when the old position i+1 was high or a new contribution covers i. The old position beyond the schedule is defined to be zero. Thus an overlap never shortens an older pulse. This representation also discards provenance. There is no way to cancel an individual source after a merge, and storage grows linearly with maximum horizon and number of outputs. Extending to multiple separated pulses per rule would require another interval decoder per simultaneous contribution or a different rule format.

## Programming

Drive command bits on ui_in[6:0] and toggle ui_in[7]. Keep the payload unchanged until uo_out[7] follows it. The loader accepts command 0 to clear, 22 commands with bit 6 high to append the lower six bits MSB first, then command 1 to start. The image is 130 bits, padded by two leading zeros. Bits 112 through 129 hold three 6-bit ascending cuts, lowest cut in the least significant field. Eight 14-bit rows start at bit zero. Within a row, bit 13 selects next state, bits 12..11 select pins, bits 10..6 encode the start position and bits 5..0 encode the exclusive end. The compiler validates the ranges. The loader enforces image length but does not validate the contents.

Before starting, state and schedules clear. The configuration register is overwritten completely on each valid load. The clocked reset and deselection invalidate the old image by resetting its bit count. Combinational gating also releases both outputs during reset or deselection. Input widths outside 1..63, asynchronous sampling margins and malformed raw programs are outside the comparison contract.

## Reproduce

Run from this directory.

```sh
iverilog -g2012 -tnull candidate.v
verilator --lint-only -Wall candidate.v
yosys span.ys
python3 sweep.py
python3 peer.py
python3 ../arena.py ribbon ledger --count 10 --seed 65537
```

- The SAT miter checks one symbolic position in the next schedule of both pins against a displacement-based membership test. Every initial bitmap, legal endpoint pair and write mask is permitted. This proves the merge and shift recurrence for one arbitrary edge. It does not establish correctness of loading, classification, synchronization or physical timing.
- The standalone sweep uses the arena's pin driver and trace decoder with a separate concatenation oracle. All 2,604 legal mask, delay and duration combinations passed in 326 loads and 173,432 samples. The last load repeats four combinations to fill its rows. The sweep covers isolated pulses. Peer and random tests cover overlaps.
- The three challenges in ../attacks/ribbon.py target deep overlap, coincident launches and deadline reversal. All passed on the unmodified Ledger design. Five targeted one-change Ledger mutants each produced a counterexample. Suppressing renewal on a live row failed only on ribbon_depth, at sample 71. This is fault sensitivity for those mutations, not a guarantee about arbitrary defects. The script only changes temporary copies.
- Initial Verilator lint flagged comparison width and an always-true comparison in the upper half of the bitmap. Explicit generation of the upper range fixed both warnings. The current lint command exits successfully.
