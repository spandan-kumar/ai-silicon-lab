# Learning a timed peripheral from observations

The learner sees **no state, cuts or rule bytes**. It asks a resettable peripheral to
emit one settled response for each high pulse. After learning, a fresh student runs
a new stream with overlapping responses. The program contains eight rules and three
cuts regardless of the training trace length.

```python
from learner.learn import learn, learn_pins

profile = learn(query)       # query([width, ...]) returns [[mask, delay, duration], ...]
profile = learn_pins(probe)  # alternatively, return a raw uio_out byte per supplied sample
```

Each callback starts with the configured peripheral in state 0. The pin adapter
supplies 12 low clocks followed by 1–3 pulses and 64 low clocks after each.
Record one byte just after each rising edge. The caller checks output enables
and unknowns. The adapter rejects missing, fragmented or changing-level responses.
The learner checks output ranges, repeated prefixes and consistency of the
inferred model with every observation.

## Why the bounded queries suffice

The [contract](../../../experiments/protocol-forge/PLAN.md) fixes four shared,
contiguous width bins over 1–63 and at most two deterministic states.
If the second state is reachable, some single width **p** enters it from reset.
If the states differ observably, some single width **d** produces different
outputs from those states. Otherwise every width always emits the same response
in either state, so no future sequence could reveal a difference.

1. Cover every ordered pair of bins without knowing the three cuts. Diagonals
   hit equal bins. An edge involving an outer bin can use width 1 or 63.
   Distinct interior bins meet at a cut, so an adjacent pair in the right
   order hits them. That gives 429 distinct ordered width pairs.
2. Probe the 63 diagonals first. Each first output supplies the reset signature
   for that width. A changed second output identifies **p = d**. If no diagonal
   changes, any distinguishing width leaves the reset state unchanged.
3. For the remaining 183 unordered pairs, ask **[x, y, x]** once. A changed
   response to y identifies access x and discriminator y. If the last x
   differs from its reset response, x distinguishes the states and therefore
   the first x left the state at reset. That makes y the access width. This
   tests both orders in one reset. Stop at the first witness.
4. With a witness, probe **[w, d]** and **[p, w, d]** for every w. The
   response to w gives the output rule, and the response to d identifies
   the successor state. If no witness exists, use the reset signatures
   for both rows and constant successor 0.
5. Split where either state's rule changes. There are at most three such
   boundaries. Fill any unused cuts by splitting equal intervals. This
   preserves behavior even if the true boundaries are unidentifiable.

Discovery costs at most 246 resets and 675 pulses. Reconstruction adds at
most 62 pairs because [d, d] was probed, plus 63 triples. The total is at
most **371 resets and 988 input pulses**, excluding clock overhead. These
are upper bounds. The pair-only control uses at most 554 resets and 1,171
pulses. No optimality claim is made. The mirror trick can save resets while
using more pulses on a particular profile.

For a peripheral whose **only** state-revealing pair is [63, 61], the regression
measured 549 resets and 1,161 pulses with pair-only probing, then 368 resets
and 982 pulses with mirrored probing. A scan of isolated widths or repeated
identical widths would miss that state entirely.

## Reproduction

Run from `workspace/protocol-forge/learner` with Python 3.11 or newer.
The peer transfer also requires Icarus Verilog and the parent harness.

```sh
python3 -m unittest -v
mkdir -p build
python3 -B stress.py > build/stress.jsonl
python3 -B stress.py > build/stress-repeat.jsonl
cmp build/stress.jsonl build/stress-repeat.jsonl
shasum -a 256 build/stress.jsonl
```

The tests check all 37,820 cut triples and all 16 ordered bin pairs for
coverage. They exercise 256 next-state tables × 16 visibility patterns at
one partition, 256 seeded random machines, malformed responses,
indistinguishable machines and narrow hidden-state transitions. A separate
breadth-first traversal compares the product of the source and inferred
machines on every width from each reachable state pair, returning a shortest
counterexample if any reachable outputs disagree. Each successful product
check establishes equivalent symbol responses for arbitrary input lengths
for that particular machine. Pin behavior under overlap additionally requires
the independent, additive OR scheduling semantics in the contract.

On 2026-12-13, Python 3.14.7 passed seven test groups. The two runs of
`stress.py` replayed each of four difficult profiles in both teaching
directions. Each run used 2,102 reset queries and 568,810 sampled training
clocks excluding load, followed by 59,024 transfer clocks and 12,850
additional student challenge clocks. The eight JSON lines matched byte
for byte across runs (SHA-256
`a0b456561df5b8c983097d9415fa180e4dfcb104a7a5491ea09571a6b433d9b3`).
This is RTL simulation. No physical measurements were taken.

## Scope and background

Correctness depends on deterministic reset, one exact pulse response per
symbol, shared cuts, two states, and state progression independent of idle
time and pending output pulses. Active membership queries cannot establish
those assumptions on arbitrary devices. A third hidden state triggered by
four consecutive inputs could evade every probe. An analog or jittery
peripheral would need a different observation model.

Prior-art check on 2026-12-13 used the query “active automata learning mealy
state identification distinguishing suffixes membership queries LearnLib
Rivest Steffen TTT paper”. [Active Learning of Symbolic Mealy Automata, §2](https://ksuenaga.github.io/papers/paper/Active_Learning_of_Symbolic_Mealy_Automata.pdf)
formalizes transitions and outputs on predicate-defined alphabets, including
intervals. [LearnLib, 10 Years Later](https://link.springer.com/chapter/10.1007/978-3-031-98685-7_7)
describes access sequences and discriminators in active learning. Those
ideas are established. The bounded cover above exploits the particular
two-state, four-bin restriction to avoid an equivalence oracle during
training. Priority for that optimization is unverified. The practical
reason to continue is a directly testable reduction in resets for difficult
profiles.
