# Packed Ribbon

The expanded architecture pays for a complete 8 × 8 transition matrix even when several states make the same promises. Packed Ribbon uses a circular store of 16 cells, indexed by the low four bits of `base[state] + class`. Several rows can overlap when every shared cell agrees, including the destination state. Identical rows may reuse the same base. A loader still configures all decisions through pins.

Seven tests execute in parallel. The first matching test selects class 1 through 7 in priority order, and no match selects class zero. Test codes 1–63 mean width at most the code, 64 means odd width, and 65–127 mean exact equality to the code minus 64. Zero disables a test on all legal widths. This lets the same hardware handle ordered thresholds, rare exceptions and parity.

## Image format

`compiler.commands(rows)` accepts the same nested sequences as the expanded prototype. The compiler tries parity, individual exceptions against a common default, contiguous thresholds and isolated singletons followed by thresholds. Per recipe it deduplicates identical rows and searches compatible circular placements, considering the most overlap first. Translation symmetry fixes the first base at zero. All placements of the generated row ordering are considered before failure. The recipe generator does **not** cover all possible predicate sequences. A ValueError may indicate compiler limitations as well as true capacity limits. Rejected programs must not be loaded.

The 321-bit image holds 16 × 15-bit transitions at offset 0, 8 × 4-bit bases at offset 240 and 7 × 7-bit tests at offset 272. Fields of each type use ascending offsets. Each transition has the same format as in [Expanded Ribbon](../expanded/README.md). Three zero pad bits precede the image on the wire. Send clear, 54 six-bit data chunks MSB first and then start, for 56 commands and 168 loader clocks. The four-clock response pipeline and two 58-bit schedules are unchanged. The contract excludes malformed raw images.

## Reproduce

From this directory, use the following commands. The optional report argument adds every memory table marked finite-pass in the supplied research run. The standalone controls do not require a report.

```sh
verilator --lint-only -Wall candidate.v
python3 test_packed.py
python3 test_packed.py ../../../runs/prelim.json
lib=../../../../loom/build/typ.lib
yosys -p "read_verilog -sv candidate.v; synth -top candidate -flatten -noabc; dfflibmap -liberty $lib; abc -liberty $lib; clean; stat -liberty $lib"
```

The Icarus tests exercise every reachable (state, width) pair by generating a separate isolated access word, followed by one dense test per table. The expected traces come from the original uncompressed tables. All eight finite-pass memory tables in the development report fit, with 1,898 successful loads and 604,323 matching samples. This demonstrates reproduction of those inferred tables only. A finite-pass label does not establish that the underlying device was identified correctly.

Additional controls include a circular wrap with all 16 cells needed, odd/even separation, an exact exception, and a mixture of thresholds and an isolated exception. Together with the inferred tables these gave 2,658 successful loads and 791,667 matching samples. Eleven invalid or oversized inputs were rejected, including three six-slot rows whose disjoint cell sets forbid overlap despite having only six distinct transitions in total. A local Yosys 0.68+post run with the CMOS5L typical Liberty file estimated 38,758.7214 µm² of cells. No clock closure or physical area claim follows from this estimate.
