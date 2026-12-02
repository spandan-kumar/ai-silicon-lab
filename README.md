# AI Silicon Lab

For a context reset or a fresh machine, start with [RESUME.md](RESUME.md) and
the [December 2 recovery checkpoint](docs/CHECKPOINT_2026-12-02.md).

AI Silicon Lab is an open-ended hardware/software research workspace for a
versioned program of computer-architecture, RTL, simulation, verification,
synthesis, and hardware/software co-design experiments.

The lab supplies capabilities and trusted measurements. It does not prescribe
a CPU, ISA, renderer, memory system, simulator, or implementation sequence.
Examples throughout the repository are illustrative rather than a solution or
required workflow.
The first experiment is a verified Doom-capable computer. The lab also now
contains the specification and research plan for an AES-256-GCM accelerator;
future experiments can use the same registry, evidence, and provenance model.

Experiment 002's implementation, attempted optimizations, current research
results and open questions are summarized in the
[AES-256-GCM progress document](experiments/aes-256-gcm/PROGRESS.md).

The open [GF(16) complexity research](experiments/gf16-multiplicative-complexity/PLAN.md)
is separate from that completed baseline. Its [generated current evidence
checkpoint](experiments/gf16-multiplicative-complexity/STATUS.md) is the short
resume entry point; [campaigns and prior-art checkpoints](tools/CAMPAIGNS.md)
describe how new claims acquire validation evidence.

Start with:

```sh
./lab/status
```

Fresh autonomous coding sessions should read [`AGENTS.md`](AGENTS.md) first.
It grants broad freedom to install tools and research the internet while
requiring every technical claim to be grounded in executed, reproducible
evidence rather than assumptions.

The primary design area is [`workspace/`](workspace/), but the agent is
authorized to maintain the repository as a whole, including adding, editing,
moving, or deleting files as needed. The evaluator and its reference data live
in [`lab/`](lab/) and [`ground_truth/`](ground_truth/), which are protected
during normal experiments. Evaluations are recorded under
[`runs/`](runs/); those files are intentionally mutable and ignored by Git.

See [`LAB.md`](LAB.md), [`EVALUATION.md`](EVALUATION.md),
[`REPRODUCIBILITY.md`](REPRODUCIBILITY.md), [`SECURITY.md`](SECURITY.md), and
[`EXPERIMENTS.md`](EXPERIMENTS.md) for the operating contract.

The experiment program is described in [`experiments/README.md`](experiments/README.md).
List and validate its manifests with:

```sh
./tools/experiment list
./tools/experiment check
```
