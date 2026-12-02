"""Resolve predecessor attempts for the small rank-four-prefix campaign.

Campaign recipes are trusted code; this adapter never supplies a scientific
verdict on its own. Actual child stdout/stderr/exit are captured by campaign.py.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('independent-census', 'pair-producer', 'pair-independent', 'audit'))
    parser.add_argument('--run', required=True, type=Path)
    parser.add_argument('--out-dir', required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    tools = root / 'workspace/aes-256-gcm/tools'
    state = json.loads((args.run / 'state.json').read_text())

    def predecessor(name, file):
        item = state['stages'][name]
        if item['status'] != 'pass':
            raise ValueError('Dependency not passed: ' + name)
        return str(args.run / item['directory'] / file)

    front = predecessor('scalar-producer', 'frontier.json')
    tsv = predecessor('scalar-producer', 'frontier.tsv')
    out = args.out_dir
    if args.action == 'independent-census':
        argv = [sys.executable, '-B', str(tools / 'verify_rank4_three_gate_prefixes.py'),
                '--out', str(out / 'census.json'), '--frontier-out', str(out / 'frontier.json'),
                '--producer-inventory', predecessor('scalar-producer', 'census.json'), '--producer-frontier', front]
    elif args.action == 'pair-producer':
        argv = [str(root / 'runs/aes-norm-frontier-pairs-20261022/scan_pairs_pilot'), tsv, str(out / 'pairs.jsonl')]
    elif args.action == 'pair-independent':
        argv = [str(root / 'runs/aes-norm-frontier-pairs-20261022/independent/full-v1/verify_pairs'), tsv, str(out / 'pairs.jsonl')]
    else:
        # The independent inventory stage must have compared every scalar case
        # and mark before the continuation scan is allowed to acquire a seal.
        inventory = json.loads(Path(predecessor('scalar-independent', 'census.json')).read_text())
        assert inventory['producer_comparison']['status'] == 'pass'
        argv = [sys.executable, '-B', str(tools / 'compare_norm_frontier_pair_scans.py'),
                '--input', front, '--producer', predecessor('pair-producer', 'pairs.jsonl'),
                '--independent', predecessor('pair-independent', 'pairs.jsonl'), '--out', str(out / 'comparison.json')]
    print(json.dumps({'delegated_argv': argv}), flush=True)
    return subprocess.run(argv, cwd=root).returncode


if __name__ == '__main__':
    raise SystemExit(main())
