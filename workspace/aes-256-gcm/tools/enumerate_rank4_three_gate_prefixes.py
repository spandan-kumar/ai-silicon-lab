"""Symbolic census: r2=r3=4 scalar prefixes, preserving actual wire spaces.

This is a four-input/three-AND slice, not all r3=4 circuits or a field theorem.
ANF multiplication and exact full-span reduction are separate from the
truth-table verifier. The all-quadratic field exclusion is a named dependency,
not a reason to omit valid scalar circuits from the original census.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time


RAW = tuple(1 << (1 << i) for i in range(4))
AFFINE = 1 | sum(RAW)
HIGH = sum(1 << m for m in range(16) if m.bit_count() > 2)
PAIRS = [(a, b) for a in range(8) for b in range(a + 1, 8)]


def combine(forms, selector):
    result = 0
    for i, form in enumerate(forms):
        if selector >> i & 1:
            result ^= form
    return result


def multiply(a, b):
    result = 0
    for i in range(a.bit_length()):
        if a >> i & 1:
            for j in range(b.bit_length()):
                if b >> j & 1:
                    result ^= 1 << (i | j)
    return result


def rows(forms):
    basis = {}
    for value in forms:
        for pivot in sorted(basis, reverse=True):
            if value >> pivot & 1:
                value ^= basis[pivot]
        if value:
            pivot = value.bit_length() - 1
            for other in basis:
                if basis[other] >> pivot & 1:
                    basis[other] ^= value
            basis[pivot] = value
    return tuple(basis[p] for p in sorted(basis, reverse=True))


def reduce(value, basis):
    for row in basis:
        if value >> (row.bit_length() - 1) & 1:
            value ^= row
    return value


def polar(form):
    return sum((form >> ((1 << a) | (1 << b)) & 1) << bit
               for bit, (a, b) in enumerate(PAIRS))


def rank(packed):
    matrix = [0] * 8
    for bit, (a, b) in enumerate(PAIRS):
        if packed >> bit & 1:
            matrix[a] ^= 1 << b
            matrix[b] ^= 1 << a
    return len(rows(matrix))


def evaluate(form, point):
    return sum(form >> m & 1 for m in range(form.bit_length()) if m & point == m) & 1


def prefix(code):
    a, b = code & 1, code >> 1
    g1 = multiply(RAW[0], RAW[1])
    forms = list(RAW) + [g1]
    g2 = multiply(RAW[2] ^ (g1 if a else 0), RAW[3] ^ (g1 if b else 0))
    return forms + [g2], [(1, 2), (4 | a << 4, 8 | b << 4)]


def census():
    groups = {}
    cases = []
    all_counts = Counter()
    lift_uv = 1 << ((1 << 4) | (1 << 5))
    lift_xy = 1 << ((1 << 6) | (1 << 7))
    for code in range(4):
        forms, factors = prefix(code)
        old = [value & ~AFFINE for value in forms[4:]]
        old_basis = rows(old)
        assert len(old_basis) == 2
        products = {}
        pair_count = 0
        for left in range(1, 64):
            for right in range(left, 64):
                pair_count += 1
                value = multiply(combine(forms, left), combine(forms, right)) & ~AFFINE
                key = reduce(value, old_basis)
                if key not in products:
                    products[key] = {'left': left, 'right': right, 'product': value, 'multiplicity': 0}
                products[key]['multiplicity'] += 1
        assert pair_count == 2016 and sum(p['multiplicity'] for p in products.values()) == 2016
        entries = []
        counts = Counter({'operand_pairs': pair_count, 'product_cosets': len(products)})
        for key, item in sorted(products.items()):
            product = item['product']
            nonlinear = rows(old + [product])
            if not key:
                counts['redundant_product_cosets'] += 1
                continue
            assert len(nonlinear) == 3
            marks = []
            for decoder in range(4):
                scalar = product ^ combine(old, decoder)
                if scalar & HIGH or rank(polar(scalar)) != 4:
                    continue
                assert reduce(scalar, old_basis) == key
                # Independently observe the actual gate DAG and scalar on all 16 inputs.
                for point in range(16):
                    wires = point
                    for gate, (a, b) in enumerate(factors + [(item['left'], item['right'])]):
                        value = ((wires & a).bit_count() & 1) & ((wires & b).bit_count() & 1)
                        wires |= value << (4 + gate)
                    decoded = (wires >> 6 & 1) ^ ((wires >> 4 & decoder).bit_count() & 1)
                    # Stored ANFs discard affine parts, which are allowed output corrections.
                    actual_product = multiply(combine(forms, item['left']), combine(forms, item['right']))
                    actual_scalar = actual_product ^ combine(forms[4:], decoder)
                    assert not (actual_scalar ^ scalar) & ~AFFINE
                    assert decoded == evaluate(actual_scalar, point)
                    assert evaluate(scalar ^ actual_scalar, point) == (decoded ^ evaluate(scalar, point))
                marks.append({'scalar_anf_hex': hex(scalar), 'polar': polar(scalar), 'old_decoder': decoder})
            if not marks:
                continue
            counts['admitted_product_cosets'] += 1
            counts['rank4_marks'] += len(marks)
            all_quadratic = not any(value & HIGH for value in nonlinear)
            counts['all_quadratic_cosets' if all_quadratic else 'nonquadratic_cosets'] += 1
            entry = {'coset': key, **item, 'rank4_choices': marks, 'all_quadratic_W3': all_quadratic}
            entries.append(entry)
            if all_quadratic:
                continue  # Separate reviewed field argument, not a scalar failure.
            basis = rows(list(nonlinear) + [lift_uv, lift_xy])
            assert len(basis) == 5
            qmarks = {mark['polar'] ^ polar(lift_uv) ^ polar(lift_xy) for mark in marks}
            assert all(rank(q) == 8 for q in qmarks)
            for mark in marks:
                scalar = int(mark['scalar_anf_hex'], 0)
                assert rows(old + [scalar, lift_uv, lift_xy]) == basis
                for point in range(256):
                    lifted = evaluate(scalar, point & 15) ^ ((point >> 4 & 1) & (point >> 5 & 1)) ^ ((point >> 6 & 1) & (point >> 7 & 1))
                    assert lifted == evaluate(scalar ^ lift_uv ^ lift_xy, point)
            group = groups.setdefault(basis, {'nonlinear_rref_hex': list(map(hex, basis)),
                'first_source': {'code': code, 'polar_coset': key}, 'source_spaces': 0, 'marked_Q_polars': set()})
            group['source_spaces'] += 1
            group['marked_Q_polars'].update(qmarks)
        cases.append({'code': code, 'counts': dict(counts), 'admitted': entries})
        all_counts.update(counts)
    output_groups = list(groups.values())
    for group in output_groups:
        group['marked_Q_polars'] = sorted(group['marked_Q_polars'])
    return {'status': 'pass', 'scope': 'r2=4,r3=4 scalar census only; no r2=3 coverage or complete field continuation',
            'counts': dict(all_counts), 'cases': cases}, {'groups': output_groups,
                'summary': {'distinct_fixed_coordinate_W5_spaces': len(output_groups),
                            'union_marked_scalar_choices': sum(len(g['marked_Q_polars']) for g in output_groups),
                            'all_quadratic_field_dependency_separate': True,
                            'scope': 'r4=6,r3=4,r2=4 necessary-condition frontier only'}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--frontier-out', required=True, type=Path)
    args = parser.parse_args()
    assert __debug__
    start = time.monotonic()
    result, frontier = census()
    result['algorithm_seconds'] = time.monotonic() - start
    result['source_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    for path, value in ((args.out, result), (args.frontier_out, frontier)):
        with path.open('x') as handle:
            json.dump(value, handle, indent=2)
            handle.write('\n')
    with args.frontier_out.with_suffix('.tsv').open('x') as handle:
        for index, group in enumerate(frontier['groups']):
            src, marks = group['first_source'], group['marked_Q_polars']
            handle.write(' '.join(map(str, [index, src['code'], src['polar_coset'], len(marks)])) + ' '
                         + ' '.join(group['nonlinear_rref_hex']) + ' ' + ' '.join(map(str, marks)) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'cases'}))
    print(json.dumps(frontier['summary']))


if __name__ == '__main__':
    main()
