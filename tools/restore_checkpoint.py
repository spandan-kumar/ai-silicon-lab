#!/usr/bin/env python3
"""Restore verified checkpoint evidence into a clone without overwriting files.

Does not download, install dependencies, apply patches, chmod, or execute code.
Only assets named by the reviewed repository index are accepted.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

from artifact_bundle import MANIFEST, SOURCE, verify_or_restore


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def copy_missing(source, destination, root):
    assert destination.is_relative_to(root)
    cursor = root
    for part in destination.relative_to(root).parts[:-1]:
        cursor /= part
        if cursor.is_symlink():
            raise ValueError('symlinked destination parent: ' + str(cursor))
        cursor.mkdir(exist_ok=True)
    if os.path.lexists(destination):
        if destination.is_symlink() or not destination.is_file() or digest(source) != digest(destination):
            raise ValueError('existing different file; never overwrite: ' + str(destination))
        return False
    with source.open('rb') as stream, destination.open('xb') as output:
        while data := stream.read(1024 * 1024):
            output.write(data)
    if digest(source) != digest(destination):
        raise ValueError('copy digest mismatch; partial destination retained')
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--index', type=Path, required=True)
    parser.add_argument('--assets-dir', type=Path, required=True)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--include-caches', action='store_true', help='Also restore archived AES build outputs and restored copies')
    args = parser.parse_args()
    root = args.repo.resolve(strict=True)
    if not (root / '.git').exists():
        parser.error('--repo must be a Git clone/worktree')
    index = json.loads(args.index.read_text())
    selected = [item for item in index['assets'] if item['name'].startswith(('runs-', 'external-context-', 'checkpoint-session'))
                or args.include_caches and item['name'].startswith(('aes-build-', 'restores-'))]
    if not selected:
        parser.error('no matching checkpoint assets')
    # Validate every selected compressed asset before writing repository files.
    for item in selected:
        name = item['asset']
        if Path(name).name != name:
            raise ValueError('unsafe asset name')
        path = args.assets_dir / name
        if path.stat().st_size != item['bytes'] or digest(path) != item['sha256']:
            raise ValueError('missing or changed asset: ' + name)
    copied = reused = 0
    for item in selected:
        with tempfile.TemporaryDirectory(prefix='aisl-checkpoint-') as temp:
            restored = Path(temp) / 'verified'
            verify_or_restore(args.assets_dir / item['asset'], restored)
            manifest = json.loads((restored / MANIFEST).read_text())
            for record in manifest['files']:
                destination = root / record['path']
                if copy_missing(restored / record['path'], destination, root):
                    copied += 1
                else:
                    reused += 1
        print(json.dumps({'asset': item['asset'], 'status': 'restored', 'new_files': copied, 'identical_existing': reused}), flush=True)
    print(json.dumps({'status': 'pass', 'new_files': copied, 'identical_existing': reused,
                      'code_executed': False, 'permissions_restored': False}))


if __name__ == '__main__':
    main()
