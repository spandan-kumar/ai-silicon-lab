# Resume AI Silicon Lab

Checkpoint date: 2026-12-02. Start here after a fresh clone or a context reset.

1. Read `AGENTS.md`, `experiments/registry.json`, then the selected experiment's
   `STATUS.md`, `experiment.json`, and `PLAN.md`. Treat dated notes as history.
2. Read [checkpoint recovery and cleanup details](docs/CHECKPOINT_2026-12-02.md)
   and restore the release evidence before attempting to revalidate run seals.
3. Inspect actual Git status, command exits, source/input hashes and current
   process handles. Do not infer a running job from an old PID or state file.

## Actual research state

The original objective remains ambitious, novel chip-design research—not merely
passing tests or building a lab framework. It is **not achieved**. Do not call
the current work a world first, a complete unrestricted GF(16) bound, or an
improved physical AES circuit. Those require additional evidence.

The AES-256-GCM simulation baseline is complete separately. The open research
contract is [GF(16) multiplicative complexity](experiments/gf16-multiplicative-complexity/experiment.json):
reduced multiplication on eight Boolean inputs and four outputs, unrestricted
XOR–AND circuits, affine operations free. This differs from bilinear/quadratic
restrictions and from the seven-output unreduced polynomial product.

Conditional branches closed so far include quintic prefixes, proper-quartic
`r4=8`, `r4=6,r3=6`, and now
[`r4=6,r3=4`](experiments/gf16-multiplicative-complexity/R4_6_R3_4_REDUCTION_REVIEW.md).
The latter uses a full-wire-preserving reorder for `r2=2/3` and an independently
checked 66-space / 84-mark necessary-pair inventory for `r2=4`. All marks are
negative. Earlier large frontier: 203,728 spaces / 207,184 marks, all negative.
These are same-team reviewed reductions plus independent mathematical
algorithms, not external peer review or proof-assistant certificates.

Remaining raw-rank cases: **`r4=6,r3=5` and `r4=7`**. Reconcile the complete
proof-dependency tree before making a global claim. No percentage-to-breakthrough
is justified. Novelty remains unverified. The frozen revision-1 PLAN still lists
some formerly open cases; current evidence and the dated proof take precedence
for status, without rewriting campaign input identities.

## Next useful research question

Prefer testing a credible construction or closing a necessary remaining case,
not another lab-infrastructure expansion. For `r4=6,r3=5`, there is one fresh
raw direction at gate four. The fresh derivative forces **one factor affine**;
the other may remain nonlinear. Preserve all old wires, every scalar mark,
constants/affine output shifts, and the whole unknown target under input
coordinate changes. Scalar-equivalent replacement is not wire preservation.
For `r4=7`, the same one-fresh warning applies at gate five. These are research
leads, not finished reductions or a prescribed implementation.

Refresh primary-source prior art before major campaigns or novelty claims.
Record exact queries, URLs/versions, facts checked, model differences, access
limitations and a continue/pivot reason. MF-167 is an author claim, not an
independently replayed proof; its evidence-pack limitations are in the dated
research ledger. Morse's unreduced-product theorem does not automatically
transfer to reduced GF(16). Recheck sources because this context can age.

## Evidence and operational rules

- Keep `lab/` and `ground_truth/` protected and unchanged during experiments.
- Reuse `tools/campaign.py` or equivalent tested plumbing. Finish with an
  independent coverage/per-case audit, not a scanner's self-reported pass.
- Preserve failures and unknowns. Model/token/cost telemetry not exposed by
  the harness is null, not zero. Never copy hidden prompts or credentials.
- Scientific archives are in the GitHub checkpoint release, not Git blobs.
  The recovery index pins every asset hash. Restore code never runs contents.
- Research tool clones contain local patches; their origins, revisions,
  patches and untracked inputs are preserved. Do not delete them casually.
- No live research campaign was observed at this checkpoint. The old
  continuation jobs are terminal. Validation time is not agent/RTL/physical time.

Current branch: `codex/experiment-2-crypto-algo`. `main` remains separate.
