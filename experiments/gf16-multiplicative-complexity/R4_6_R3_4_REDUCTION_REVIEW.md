# The `r4=6, r3=4` reduction: preserve the five-wire space

Review date: 2026-10-25. This note supplies reviewed algebra and a small
complete coverage formulation. It is not a proof-assistant development,
external review, a complete unrestricted GF(16) lower bound, or a novelty
claim. The residual inventory now has a completed numerical replay and
every-case audit, linked below; that finite evidence is distinct from
the mathematical reductions reviewed here.

## Setting and inherited dependencies

Work modulo the full affine space `A` of Boolean functions on eight inputs.
Products are Boolean products: `x*x=x`. Every coordinate change below is
one common invertible **affine raw-input** change, transporting the whole
unknown field target and every available wire together. No nonlinear
input substitution or scalar-only replacement is used.

Assume the reviewed first-target-at-five reductions for a hypothetical
eight-AND full field multiplier. Write `W_i=A+<g1,...,g_i>`, and let `r_i`
be the span rank of all raw operand covectors through gate `i`. The
[input-normal-form note](../aes-256-gcm/GF16_FIVE_GATE_INPUT_NORMAL_FORM.md)
and its later
[constant-rewrite explanation](../aes-256-gcm/GF16_QUINTIC_PREFIX_BOUND.md)
permit constant-free product representatives with unit-triangular wire
rewrites. These preserve prefix spaces and raw-prefix ranks; they do not
claim that all actual wire truths are unchanged.

The other dependencies used here are the reviewed
[Q-by-four exclusion](../aes-256-gcm/GF16_EARLY_SCALAR_BOUND.md) and the
[all-quadratic-first-four field exclusion](../aes-256-gcm/GF16_QUARTIC_PREFIX_FRONTIER.md#why-code-zero-needs-its-own-field-argument).
Their semantic reductions and finite certificates remain explicit
dependencies, not consequences of the small scalar census proposed here.

In the proper first-target-at-five case, a redundant earlier AND could be
removed and the target scheduled by four, already excluded. Thus the first
gate can be taken nonlinear, with two independent raw factors. In the
`r3=4` branch, `r2=2,3,4` exhausts the possibilities.

## Two genuine affine peels

If `r4=6`, the fifth product has two fresh raw directions, say `x,y`.
As in the existing rank-six reduction, quadraticity of its decoded target
`Q` forces both old factors affine. An invertible affine shear of `x,y`,
fixing all first-four gate functions, gives

```text
g5 = x*y,             Q = R6+x*y mod A,
R6 in W4,            rank(R6)=6.
```

Now suppose `r3=4`. Gate four similarly has two fresh directions `u,v`
over four old coordinates `z`. Since `R6` cannot lie in `W3` (which
depends on only four raw directions modulo affine terms), its decoder
uses gate four. Write that actual product `(u+C(z))*(v+D(z))`.
The coefficients of `u` and `v` in the quadratic decoder force `C,D`
affine. A second common affine shear, fixing the first-three functions,
puts it at `u*v`. Reexpress the fifth fresh coordinates under that same
common coordinate change if necessary. Consequently

```text
W5 = A+<g1,g2,g3,u*v,x*y>,
Q  = R4+u*v+x*y mod A,
R4 in W3,             rank(R4)=4.
```

The rank statement uses a direct sum on disjoint coordinate blocks:
`rank(Q)=rank(R4)+2+2=8`. This is a wire-space equality, not just an
equivalent scalar circuit.

Two immediate reductions are safe:

- If `R4 in W2`, schedule `g1,g2,u*v,x*y` first. The target `Q` is
  then available by four, and the displaced third gate can still be
  computed fifth from its old operands. The entire `W5` is retained.
- If `W3` is quadratic, the original first three gates and `u*v` are
  all quadratic. The all-quadratic-first-four field argument applies.

The second conclusion does **not** say that every three-gate circuit
computing a rank-four scalar has quadratic actual wires.

## `r2=2`: the quadratic-prefix case

The first two gates depend on only two raw coordinates. Every Boolean
function on those coordinates has degree at most two. Gate three adds
two fresh directions. Since its new quadratic decoder has rank four,
the same two-fresh argument forces its two old factors affine. Thus
`g3` is also quadratic and `W3` is quadratic. This subcase is covered by
the all-quadratic-first-four dependency.

## `r2=3`: a reorder retaining the nonlinear wire

If `W2` is quadratic, proper new `R4=g3+w2` forces `g3` quadratic as
well, so use the preceding quadratic-prefix reduction. It remains to
consider a nonquadratic `W2` on three raw coordinates.

Normalize the first product to `p=a*b`. A local invertible operand-basis
change at gate two isolates its one fresh raw coordinate `z`, retaining
the Boolean product correction. Thus, up to an old-space correction,

```text
g2 = (z+D(a,b))*F(a,b).
```

Here `D,F` are arbitrary functions available after the first AND, not
assumed affine. All functions on two inputs lie in `A2+<p>`.
The product `D*F` is therefore old. Nonquadraticity forces the `a*b`
coefficient of `F` to be one; write

```text
F = a*b+s*a+t*b+c.
```

The **common affine translation** `a'=a+t, b'=b+s` gives
`F=a'*b'+c+s*t`. The old `p` changes only by an affine function.
The constant multiple of `z` is affine and can be removed from the
wire representative. Hence, renaming coordinates,

```text
W2 = A3+<a*b,a*b*z>.
```

This is not the invalid nonlinear shear `z -> z+D(a,b)`. The term
`D*F` was removed as an old **wire correction**, and only the displayed
raw translation was used to normalize `F`.

Gate three also has one fresh raw coordinate, now `w`. Isolating it by
the same operand-basis identity gives a product `C(z)*(w+B(z))` plus
an old correction, where `C,B in W2`. Because `R4=g3+w2` is quadratic,
its fresh derivative forces `C` affine. Its constant part contributes
only an affine fresh term and an old multiple of `B`, so it can be
removed without changing `W3`. Write the remaining factor

```text
ell = e_a*a+e_b*b+e_z*z.
```

Remove only `B`'s raw-affine part by the invertible affine shear of
`w`. Its remaining part is a combination of `a*b` and `a*b*z`.
The two exact Boolean identities

```text
ell*(a*b)   = (e_a+e_b)*a*b+e_z*a*b*z,
ell*(a*b*z) = (e_a+e_b+e_z)*a*b*z
```

show that the entire residual old-factor product belongs to `W2`.
Therefore, with the sheared coordinate renamed `w`,

```text
W3 = A4+<a*b,a*b*z,ell*w>.
```

Its quadratic subspace modulo `A4` is `<a*b,ell*w>`; the cubic monomial
`a*b*z` is independent of those quadratics. A new quadratic member is
`R4=ell*w+eta*a*b mod A4`. Its four-by-four alternating Pfaffian is
`eta*e_z`. Thus rank four forces `eta=e_z=1`, giving

```text
R4 = a*b+ell*w mod A4,     ell=z+e_a*a+e_b*b.
```

Now compute the following five actual AND products:

```text
h1=a*b,  h2=ell*w,  h3=u*v,  h4=x*y,  h5=h1*z.
```

The first four make `Q=h1+h2+h3+h4 mod A` available. At gate five the
new wire space equals the entire original `W5`, including the nonlinear
wire `a*b*z`. Every original suffix operand and decoder can therefore
be recovered by a free affine combination at the same AND budget.
The Q-by-four exclusion applies to this reordered **full circuit**.

This proves the `r2=3` reduction without asserting that its actual
original gates were quadratic or discarding its cubic resource.

## `r2=4`: exact covering finite formulation

Use the first four independent raw factors as coordinates `a,b,c,d`.
No raw relation or raw-pair quotient is needed. The complete two-gate
topology list is exactly

```text
p=a*b,   h=(c+alpha*p)*(d+beta*p),   alpha,beta in F2.
```

The zero topology has quadratic `W2`; a proper new quadratic decoder
then forces quadratic `g3`, giving the earlier quadratic-prefix
reduction. For each of the other three topologies, take **every**
unordered pair (including equal/zero factors) from the 64-element
constant-free span of `a,b,c,d,p,h`, and every old decoder in `<p,h>`.
Keep precisely those residues that are quadratic of rank four.

Including zero would give `64*65/2=2080` unordered operand pairs and
four decoders per topology. The implementation safely omits the 64 pairs
containing a zero factor: their product is old and cannot introduce a
new scalar direction. It scans all `63*64/2=2016` unordered nonzero
pairs per topology, including equal factors, and retains a separately
identified redundant product coset. An old scalar is handled by the
Q-by-four reduction, not interpreted as a failed scalar search.
This is a complete scalar-extension census, not the suffix exclusion
itself. A factor constant changes a product only by
available old functions and a constant, already included by the old
decoder and free affine output corrections. No constant case is lost.

For every retained polar `R`, preserve the **full** fixed-coordinate
space

```text
W5=A8+<p,h,R,u*v,x*y>,   Q=R+u*v+x*y mod A8.
```

Retain both marks if `R` and `R+p` have rank four. A distinct `R`
scalar may define the same unmarked space; deduplication by full
function-space RREF is safe only while taking the union of all marks.
No arbitrary-GL quotient, scalar replacement, or chosen-one-mark
shortcut is part of this coverage statement.

A concrete admitted nonlinear-prefix example is

```text
p=a*b,
h=d*(c+p),
g3=(a+d)*(b+c+p),
R=h+g3=a*c+b*d.
```

Both `h` and `g3` are cubic. The equality follows by Boolean expansion;
`R` and `R+p` both have rank four. This refutes a proposed reduction
that simply replaces all actual three-gate rank-four prefixes by
quadratic ones. A correct replacement would have to retain the full
space and an implementable same-budget schedule, as above.

## Completed numerical gate

The retained
[result record](records/rank4-prefix-result-20261025.json) and
[portable campaign recipe](campaigns/rank4-prefix-20261025.json)
identify the actual run `runs/gf16-rank4-prefix-campaign-20261025`.
Its source/input/output seals and actual command receipts revalidate;
the campaign reports `verified`. The scalar producer and independent
truth-table/full-function-space census agree on all four topologies,
all **8,064** unordered nonzero operand pairs, every admitted coset,
all scalar marks, and all lifted full wire spaces.

The complete scalar census contains 81 admitted spaces and 111 rank-four
marks. Its 15 all-quadratic spaces / 27 marks are handled by the separate
reviewed field dependency. The remaining **66 fixed-coordinate `W5`
spaces and 84 marked `Q` directions** receive complete first-suffix scans.
Every-case comparison agrees on **540,606** nonzero left examinations,
**3,277,056** eligible unordered pairs and **681,750** nonzero quadratic
polar cosets, along with the old quadratic spaces, mark memberships,
right-kernel histograms and all per-case counters. All 84 marked
necessary-condition tests are negative. These are two same-team
mathematical algorithms, not external peer review or formalization.

To connect that numerical result to the full field branch, `W4` depends
on six old coordinates, so no quadratic in `W4` has rank eight.
Every nonzero field-target direction has rank eight. Since `W5/W4`
is one-dimensional and contains the target mark `Q`, its target
intersection is precisely `<Q>` modulo `A`. The remaining three gates
must supply exactly the three missing target dimensions. Their first
product must therefore have an old-wire correction equal to a new
quadratic target direction `t`, with `rank(t)=rank(t+Q)=8`.
The complete scans test this necessary condition, allowing nonlinear
products whose high part cancels against the old wire space and testing
every quadratic old-space offset. Their negative result contradicts the
required suffix. Thus the `r2=4` case is excluded under the named
dependencies; together with the preceding algebra, this closes the
**`r4=6,r3=4` branch only**.

## Executed small algebra controls

The standalone
[truth-table control](../../workspace/aes-256-gcm/tools/verify_rank3_two_gate_peel.py)
uses direct truth-vector AND and an independent Mobius transform, not the
symbolic scalar producer. It checks:

- all 512 two-fresh product/old-decoder cases on a complete two-variable
  old function space: 128 quadratic decoders, including 64 rank-four ones;
- 9,216 one-fresh `W2` translation controls, covering every nonlinear
  two-input factor, every other two-input function, first-product
  constants, six local operand bases and three output shifts;
- all 1,024 affine-factor/old-factor third products in the canonical
  `r2=3` space, including factor constants and all old raw-affine terms;
- every one of the resulting 512 rank-four decoders: exact full `W5`
  equality and availability of the rank-eight target by four after the
  explicit reorder, on all 256 inputs;
- the 16-row nonlinear `r2=4` counterexample above.

The initial command exited zero and wrote
`runs/gf16-rank3-two-gate-peel-20261025-controls.json`; its directly
measured software wall time was 0.403072124812752 seconds. Command-level
capture and any later repetition are retained separately by the parent
research attempt. These controls support the algebra; they do not
replace a coverage proof or establish a general productivity claim.

Replay with a fresh output path and assertions enabled:

```sh
python3 -B workspace/aes-256-gcm/tools/verify_rank3_two_gate_peel.py --out runs/gf16-rank3-peel-replay.json
```

## Prior-art and claim boundary

Dated primary-source query on 2026-10-25:
`multiplicative complexity quadratic Boolean functions three AND gates four variables nonlinear intermediate circuits Mirwald Schnorr`.

The retrieved primary
[Calik--Sonmez Turan--Peralta paper](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=928931)
classifies **scalar** affine-equivalence classes of multiplicative
complexity three and four. The
[Mirwald--Schnorr publisher abstract](https://www.sciencedirect.com/science/article/pii/0304397592902358)
states the scalar quadratic rank formula and a computational-independence
characterization for two quadratic forms. Neither checked statement
justifies replacing an arbitrary three-wire prefix while preserving its
nonlinear resource for a later field computation. The current proof
instead supplies the displayed explicit wire-space construction.
The original full 1992 proof was not executed or independently verified
here. Priority for the particular resource-preserving reduction remains
**unverified**; this bounded search is not an absence or novelty proof.

Decision value: the `r2=2/3` algebra leaves only the tiny, exact `r2=4`
inventory for suffix replay, now independently audited as negative. This
does not settle `r4=6,r3=5`, `r4=7`,
or the global unrestricted eight-AND question. No AES or physical PPA
claim follows.
