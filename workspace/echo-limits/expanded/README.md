# Expanded Ribbon

An arbitrary width can now select any of eight symbols. Each of eight states has one transition per symbol. The shared width map removes the contiguous-bin assumption. For example, even widths can alias one class and odd widths another, across all states.

## Compile and load

Pass `rows[state][width-1] = [next_state, mask, delay, duration]` to `compiler.commands(rows)`. Provide 1–8 rows of exactly 63 entries each. Next state must name one of the supplied rows. Mask is 1–3, delay 4–31 and duration 1–31. State zero is initial. The compiler accepts Python lists and tuples of integers and rejects invalid tables with ValueError.

A symbol identifies a **whole column** of the table, including next states. Two widths alias only if their transitions coincide in every supplied state. With the supplied state numbering fixed, more than eight distinct columns cannot fit. This is not state minimization. Merging equivalent states upstream may reduce the column count.

The result is 194 seven-bit host commands. Start with request low through reset. Toggle ui_in[7] per command, holding ui_in[6:0] until uo_out[7] follows the request. The compiler sends 0 to clear, 192 chunks with bit 6 set and 1 to start. The loader waits for the full 1,152-bit image before arming. The host is responsible for image contents. Status bit 6 reports running, bit 5 reports image complete and bits 4..0 report the chunk count modulo 32. A new clear grants permission to reprogram.

Six-bit chunks arrive most significant first. The bottom 960 bits hold 64 transitions, each 15 bits at offset 15 × (8 × state + symbol). Bits 14..12 encode the next state, 11..10 select pins, 9..5 encode delay minus four and 4..0 encode duration. The upper 192 bits hold 64 three-bit symbols starting at offset 960 + 3 × width. Width zero is reserved. Unused slots are filled with zeros.

## Schedule

As in the original Ribbon, a falling edge first sampled at F reaches the classifier at F+2. Register the width symbol then and consume the transition at F+3. At F+4 the scheduler shifts two 58-bit pin schedules and ORs in each requested half-open interval. The upper endpoint is now computed from start plus duration. Relative to storing each upper endpoint explicitly, this saves one bit per transition and adds a six-bit addition in the interval decoding path. The FIFO-free approach still cannot revoke earlier requests, arbitrate conflicting drivers or condition behavior on low gaps.

## Reproduce

From this directory run

```sh
python3 test_expanded.py
iverilog -g2012 -tnull candidate.v
verilator --lint-only -Wall candidate.v
yosys -Q -p 'read_verilog -sv candidate.v; hierarchy -check -top candidate; proc; check -assert'
```

The Python suite uses the Protocol Forge pin testbench. It checks malformed input rejection, shared-column capacity including a transition differing only in next state, and pin waveforms using an independent event-counting oracle. Eight cyclic machines exercise every supplied state and width in isolation, followed by dense traffic. A ninth machine tests columns indistinguishable in state zero alone. The development run checked 221,747 samples from nine image loads, each taking 582 clocks. Lint and elaboration passed. These are functional tests, with no post-route timing or physical validation.
