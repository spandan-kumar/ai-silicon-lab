# Checkpoint, recovery and cleanup — 2026-12-02

Code, proof notes, exact experiment contracts and compact provenance live on
`codex/experiment-2-crypto-algo`. Large raw evidence and preserved cache outputs
are attached to the [checkpoint release](https://github.com/spandan-kumar/ai-silicon-lab/releases/tag/checkpoint-2026-12-02).
The [asset index](../experiments/gf16-multiplicative-complexity/records/checkpoint-assets-20261202.json)
pins filenames, SHA-256, byte counts and recovery URLs. A release is an archival
checkpoint, not a claim that the research objective is achieved.

## Fresh machine

```sh
git clone --branch codex/experiment-2-crypto-algo https://github.com/spandan-kumar/ai-silicon-lab.git
cd ai-silicon-lab
python3 --version
./tools/experiment check
```

GF(16) checkers use Python's standard library and a C++20 compiler. The
recorded host is macOS arm64 with Python 3.14.7, Apple Clang 17.0.0,
Verilator 5.050 and Yosys 0.68+post (`c12172fbae8af5e20f6fb52e3d4e92d56ed587b6`).
These are observed versions, not a guarantee another version is equivalent.
On a new Mac, Xcode command-line tools plus Homebrew Python, Verilator, Yosys,
Make, pkg-config and OpenSSL provide the baseline. Install them deliberately;
the checkpoint does not silently install software or access credentials.
The research alone does not require an FPGA, a cloud account, or an API key.

To restore scientific evidence, download assets to a directory outside the
clone, then use the checked restoration helper:

```sh
gh release download checkpoint-2026-12-02 --repo spandan-kumar/ai-silicon-lab --dir ../aisl-checkpoint-assets
python3 tools/restore_checkpoint.py --index experiments/gf16-multiplicative-complexity/records/checkpoint-assets-20261202.json --assets-dir ../aisl-checkpoint-assets --repo .
```

Default restoration selects `runs-*`, external-context and checkpoint-session assets. It verifies
every compressed asset's size/hash, then the complete bundle manifest and
payload hashes. Existing identical files are reused; different files or
symlinked parents are refused. It does not execute code, apply patches, or set
execute permissions. Review the restored source and native binaries before
running them. Assets `aes-build-*` and `restores-*` are optional historical cache
backups; `--include-caches` restores them too. Restoration needs spare space for
one uncompressed part as well as the final files. Keep all source-license files.

Native binaries are historical arm64 evidence. For a new scientific scan on a
different platform, compile the frozen C++ source and record a **new** binary,
recipe and attempt identity. Do not edit old receipts or hashes to adopt the
new executable. The pure-Python finalizer can audit preserved historical scan
outputs without executing their binaries.

## Validate after restoring

```sh
python3 -m unittest discover -s tools -p 'test_*.py' -v
python3 -m unittest discover -s workspace/aes-256-gcm/tools -p test_frontier_pair_comparison.py -v
python3 -B workspace/aes-256-gcm/tools/verify_rank3_two_gate_peel.py --out /absolute/fresh-peel-controls.json
python3 -B workspace/aes-256-gcm/tools/finalize_frontier_campaign.py --root . --campaign experiments/gf16-multiplicative-complexity/campaigns/frontier-pairs.json --out /absolute/fresh-frontier-audit.json
./lab/status
```

Use fresh outputs. The larger finalizer checks all 203,728 states and 207,184
marks against preserved actual exits, source/input/binary hashes, and both
algorithm outputs. These checks do not re-prove the reduction lemmas.
`STATUS.md` is a dated checkpoint. The old prior-art review ledgers expire for
**new campaigns**; do not backdate a new run just to pass their freshness gate.
Inspect archived seals and hashes as historical evidence, refresh research,
then create a new run identity. December validation did not relabel October
native scans as new December scans.

## Other lab capabilities

- AES rebuild: `make -C workspace/aes-256-gcm simulation-complete`. Synthesis
  tools and native compilers must really exist. `asic-synthesis` fetches the
  pinned Nangate45 library through `tools/fetch_nangate45.py`. This is not a
  placed-and-routed chip or measured power result.
- Doom firmware: `workspace/tools/bootstrap-riscv-toolchain` pins xPack
  RISC-V GCC 14.2.0-3 for Darwin arm64 with a checksum, then
  `make -C workspace/firmware/doom`. Other hosts need an appropriate recorded
  cross-toolchain and `RISCV_PREFIX`.
- Optional masked-schedule Python dependencies:
  `workspace/aes-256-gcm/tools/requirements-hpc2-schedule.txt`.
- External research clones: see [upstream recovery identities](upstreams-recovery-20261202.json)
  and the checkpoint index's archived local patches. Clone the correct revision before
  applying its patch and restoring untracked inputs. Generated dependency
  installs are reconstructible; no hidden credentials are included.

If the default evidence restore has already populated an external-tool folder
with untracked inputs, do not clone over it. Clone the pinned upstream into a
separate fresh directory, apply its reviewed patch there, then copy only the
archived untracked inputs needed for that tool. Preserve the original inputs
and avoid overwriting different files. The canonical upstream URLs are labeled
as inventory-reported; the recorded local commit IDs are directly measured.

## Cleanup boundary

Only explicit, untracked AES build outputs (excluding `research-tools` and
`schedule-venv`) and two duplicate restored trees were removed: 112 exact
targets, totaling 3,546,621,395 regular-file bytes (about 3.5 GB).
Every removed regular file must match a locally verified archive and an
uploaded GitHub asset digest first. The actual removal log is
`experiments/gf16-multiplicative-complexity/records/cleanup-20261202.json`.
The [publication attestation](../experiments/gf16-multiplicative-complexity/records/checkpoint-publication-20261202.json)
records GitHub asset digests and validation outcomes. All 25 recovery archives
and the index are uploaded and verified; the source checkpoint tag points at
`1dbf14b1c1d88d70da97f17a882d811a50168c1b`. A subsequent branch commit records
cleanup/publication bookkeeping without changing scientific sources.
No broad `git clean`, reset, home-directory cleanup, evaluator modification,
or removal of scientific `runs/`, toolchains or registered worktrees is used.
Local external-tool edits and the restored permission-error/retry evidence
are preserved in recovery assets before cleanup.

The CaDiCaL `src/configure` symlink is intentionally not followed into the
archive; its target is recorded in `external-context-*`. It is retained locally
and regenerable from the upstream checkout. `.git` internals of external clones
are not included in data bundles; their revision identities and patches are.

No guarantee is made that every third-party theorem is correct, every old
experiment remains buildable unchanged on a different host, or the research
is novel. Missing validation remains missing, not a fabricated success.
