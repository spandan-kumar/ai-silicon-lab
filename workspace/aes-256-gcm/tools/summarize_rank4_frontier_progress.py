"""Generate a dated joint checkpoint; never infer proof status from a zero exit."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    exp = root / 'experiments/gf16-multiplicative-complexity'
    closure_path = exp / 'records/r4-6-r3-4-closure-20261025.json'
    closure = read(closure_path)
    verified = True
    diagnostics = []
    for recipe, record, run in (
        ('finalize-frontier-all-inputs.json', 'frontier-finalization-all-inputs-attempt-20261023.json', 'gf16-frontier-finalization-all-inputs-20261023'),
        ('rank4-prefix-20261025.json', 'rank4-prefix-attempt-20261025.json', 'gf16-rank4-prefix-campaign-20261025')):
        argv = [sys.executable, str(root / 'tools/campaign.py'), 'status', '--recipe', str(exp / 'campaigns' / recipe),
                '--record', str(exp / 'records' / record), '--run-dir', str(root / 'runs' / run), '--as-of', args.as_of]
        check = subprocess.run(argv, capture_output=True, text=True)
        state_path = root / 'runs' / run / 'state.json'
        okay = check.returncode == 0 and read(state_path)['status'] == 'verified'
        verified &= okay
        diagnostics.append((run, okay, check.stderr.strip(), sha(state_path)))
    verified &= closure['status'] == 'same-team-reviewed-conditional-branch-exclusion'
    for item in closure['mathematical_dependencies']:
        verified &= sha(root / item['path']) == item['sha256']
    for item in closure['analytic_controls']:
        verified &= read(root / item['path'])['status'] == 'pass' and sha(root / item['path']) == item['sha256']
    lines = ['# GF(16) research — current evidence checkpoint', '',
             'Generated: ' + datetime.now(timezone.utc).isoformat(),
             'Experiment: **in progress**. Novelty: **unverified**.',
             'Current evidence validation: **' + ('pass' if verified else 'invalid / pending') + '**.', '',
             'The AES baseline is complete separately. These are conditional mathematical branch results, not a global solution or physical AES improvement.', '']
    if verified:
        lines += ['- Prior r4=8 numerical frontier: 203,728 states / 207,184 marks, all negative; current identities and seal revalidated.',
                  '- New r4=6,r3=4 branch: r2=2/3 use reviewed algebra preserving the full old-wire space; r2=4 uses two complete scalar methods and two necessary-pair scans.',
                  '- New census: 8,064 operand pairs; 81 scalar-prefix spaces / 111 marks before the separate all-quadratic exclusion; 66 lifted spaces / 84 marks remain.',
                  '- Both necessary-pair scans are negative on every remaining mark; 540,606 left forms, 3,277,056 pairs and 681,750 nonzero cosets agree case by case.',
                  '- Analytic peel controls and corruption controls pass. Archive restore/replay also passes after deliberately enabling the two reviewed binaries; the initial permission failure remains retained.', '']
    else:
        lines += ['Do not promote or reuse the branch claims until the invalid evidence is resolved.', '']
    lines += ['Remaining: **r4=6,r3=5** and **r4=7**, then complete dependency-tree reconciliation and novelty review.',
              'The earlier PLAN revision is retained as a frozen campaign input; its old open-case list is historical. This checkpoint identifies the current smaller remainder.', '',
              '[New proof and dependencies](R4_6_R3_4_REDUCTION_REVIEW.md) · [New numerical result](records/rank4-prefix-result-20261025.json) · '
              '[Research ledger](research/rank4-prefix-20261025.json) · [Contract](experiment.json)', '',
              f'Closure record SHA-256: `{sha(closure_path)}`', '']
    for name, okay, error, digest in diagnostics:
        lines += [f'- `{name}`: {"verified" if okay else "invalid"}; state SHA-256 `{digest}`' + (f'; {error}' if error else '')]
    lines += ['', 'Same-team review and independent algorithms, not external peer review or formal proof. No world-first, global eight-AND exclusion, full improved AES circuit or physical PPA claim.',
              'This is a generated checkpoint, not a live monitor. Rerun this generator before reuse.', '']
    args.out.write_text('\n'.join(lines))
    print(args.out)
    return 0 if verified else 1


if __name__ == '__main__':
    raise SystemExit(main())
