"""Independent truth-table census: first-three raw rank four, r2=4.

The four fixed first-two-gate topologies and every unordered nonzero pair of
their six-wire combinations are enumerated. Deduplication is by the complete
nonlinear wire span modulo affine functions, never by scalar equivalence.
Every rank-four quadratic mark newly appearing at gate three is retained.
The two disjoint-product lift preserves every old wire and is checked on all
256 inputs. Omitting all-quadratic W3 from the lifted inventory needs the
separate field-target lemma; this program does not establish that lemma.

No producer/scanner imports, no pair continuation search, no global theorem
or novelty claim. Assertions must remain enabled.
"""
import argparse
from collections import Counter
import copy
import hashlib
import itertools
import json
from pathlib import Path
import random
import time


def combine(rows, selector):
    value = 0
    for index, row in enumerate(rows):
        if selector >> index & 1:
            value ^= row
    return value


def mobius(table, width):
    for bit in range(width):
        for mask in range(1 << width):
            if mask >> bit & 1 and table >> (mask ^ (1 << bit)) & 1:
                table ^= 1 << mask
    return table


def truth(form, width):
    return sum((sum(form >> mask & 1 for mask in range(1 << width)
                    if point & mask == mask) & 1) << point
               for point in range(1 << width))


def affine_mask(width):
    return 1 | sum(1 << (1 << bit) for bit in range(width))


def nonlinear(form, width):
    return form & ~affine_mask(width)


def degree(form):
    return max((mask.bit_count() for mask in range(form.bit_length())
                if form >> mask & 1), default=0)


def rows(values):
    """Complete descending-pivot Gauss--Jordan sweep, including zero rows."""
    values = list(values)
    used = 0
    for bit in range(max((v.bit_length() for v in values), default=0) - 1, -1, -1):
        pivot = next((i for i in range(used, len(values)) if values[i] >> bit & 1), None)
        if pivot is None:
            continue
        values[used], values[pivot] = values[pivot], values[used]
        for i in range(len(values)):
            if i != used and values[i] >> bit & 1:
                values[i] ^= values[used]
        used += 1
    assert not any(values[used:])
    return tuple(values[:used])


def reduce(form, basis):
    for row in basis:
        if form >> (row.bit_length() - 1) & 1:
            form ^= row
    return form


def polar(form, width):
    return sum((form >> ((1 << a) | (1 << b)) & 1) << i
               for i, (a, b) in enumerate(itertools.combinations(range(width), 2)))


def rank(form, width):
    matrix = [0] * width
    for a, b in itertools.combinations(range(width), 2):
        if form >> ((1 << a) | (1 << b)) & 1:
            matrix[a] ^= 1 << b
            matrix[b] ^= 1 << a
    return len(rows(matrix))


def make_prefix(code, width):
    raw = [sum((point >> bit & 1) << point for point in range(1 << width))
           for bit in range(width)]
    a, b = code & 1, code >> 1
    g1 = raw[0] & raw[1]
    g2 = (raw[2] ^ (g1 if a else 0)) & (raw[3] ^ (g1 if b else 0))
    # Operand selectors use four original raw wires followed by the two ANDs,
    # irrespective of the ambient evaluation width.
    return raw, [*raw[:4], g1, g2]


def controls():
    rng = random.Random(20261025)
    for _ in range(128):
        form = rng.getrandbits(16)
        assert mobius(mobius(form, 4), 4) == form
        assert mobius(form, 4) == truth(form, 4)
    # Proper-cubic product control, with no rank-four assertion for this one.
    _, wires = make_prefix(0, 4)
    left, right = 1 | 32, 2 | 32
    product = combine(wires, left) & combine(wires, right)
    example = nonlinear(mobius(product, 4), 4)
    marks = [example ^ combine([mobius(wires[4], 4), mobius(wires[5], 4)], s)
             for s in range(4)]
    assert degree(example) == 3
    assert all(mobius(truth(v, 4), 4) == v for v in marks)
    # Actual nonlinear prefix with a new rank-four scalar: g2=(x2+g1)*x3,
    # g3=x3*g1, and R4=g1+g2+g3=x0*x1+x2*x3. Retain g2, not a scalar-
    # equivalent replacement. The full W3 has one cubic direction.
    _, wires = make_prefix(1, 4)
    product = combine(wires, 8) & combine(wires, 16)
    old = [mobius(value, 4) for value in wires[4:]]
    scalar = mobius(product ^ combine(wires[4:], 3), 4)
    assert mobius(product, 4) == 0x800 and scalar == 0x1008
    assert degree(scalar) == 2 and rank(scalar, 4) == 4
    assert all(degree(combine(old, s)) != 2 or rank(combine(old, s), 4) != 4
               for s in range(4))
    assert len(rows([*old, mobius(product, 4)])) == 3
    assert any(degree(v) > 2 for v in rows([*old, mobius(product, 4)]))
    constant_shift_checks = 0
    for code in range(4):
        _, available = make_prefix(code, 4)
        combinations = [combine(available, mask) for mask in range(64)]
        old_basis = rows([mobius(v, 4) for v in available[4:]])
        for left in range(1, 64):
            for right in range(left, 64):
                base = nonlinear(mobius(combinations[left] & combinations[right], 4), 4)
                expected = rows([*old_basis, base])
                for lc, rc in ((0, 1), (1, 0), (1, 1)):
                    shifted = mobius((combinations[left] ^ (0xffff if lc else 0))
                                     & (combinations[right] ^ (0xffff if rc else 0)), 4)
                    assert rows([*old_basis, nonlinear(shifted, 4)]) == expected
                    constant_shift_checks += 1
    return {'status': 'pass', 'Mobius_direct_truth_controls': 128,
            'constant_operand_shifts_preserve_full_W3': constant_shift_checks,
            'nonlinear_actual_product_control': {
                'code': 0, 'left': 33, 'right': 34,
                'product_anf_hex': hex(example), 'degree': degree(example)},
            'new_rank4_scalar_in_actual_cubic_prefix': {
                'code': 1, 'left': 8, 'right': 16, 'old_decoder': 3,
                'third_gate_anf_hex': '0x800', 'scalar_anf_hex': hex(scalar),
                'scalar_polar_rank': rank(scalar, 4), 'truth_rows': 16}}


def census():
    cases, all_spaces = [], {}
    counts = Counter()
    for code in range(4):
        _, wires = make_prefix(code, 4)
        old_forms = [mobius(value, 4) for value in wires[4:]]
        old_rows = rows(nonlinear(value, 4) for value in old_forms)
        assert len(old_rows) == 2
        combos = [combine(wires, mask) for mask in range(64)]
        assert len(set(combos)) == 64
        spaces = {}
        pair_counts = Counter()
        coset_multiplicities = Counter()
        for left in range(1, 64):
            for right in range(left, 64):
                pair_counts['all_unordered_pairs'] += 1
                product_table = combos[left] & combos[right]
                product = mobius(product_table, 4)
                assert truth(product, 4) == product_table
                candidate = nonlinear(product, 4)
                coset = reduce(candidate, old_rows)
                coset_multiplicities[coset] += 1
                if not coset:
                    pair_counts['does_not_add_nonlinear_wire'] += 1
                    continue
                key = rows([*old_rows, candidate])
                assert len(key) == 3
                marks = {}
                for decoder in range(4):
                    scalar = nonlinear(product ^ combine(old_forms, decoder), 4)
                    if degree(scalar) == 2 and rank(scalar, 4) == 4:
                        assert reduce(scalar, old_rows)
                        assert truth(scalar, 4) == (
                            product_table ^ combine(wires[4:], decoder)
                            ^ truth((product ^ combine(old_forms, decoder)) & affine_mask(4), 4))
                        marks[scalar] = decoder
                if key in spaces:
                    # Same complete W3 may arise from a different actual gate;
                    # verify every scalar direction survives that true span
                    # equivalence, rather than assuming scalar equivalence.
                    assert set(marks) == set(spaces[key]['marks'])
                    pair_counts['duplicate_full_W3'] += 1
                    continue
                entry = {'basis': key, 'code': code,
                         'coset': reduce(candidate, old_rows), 'left': left,
                         'right': right, 'product': product, 'marks': marks,
                         'all_quadratic': all(degree(v) <= 2 for v in key)}
                spaces[key] = entry
                if marks:
                    all_spaces.setdefault(key, []).append(entry)
        assert pair_counts['all_unordered_pairs'] == 2016
        marked = [entry for entry in spaces.values() if entry['marks']]
        result = {'code': code, **pair_counts,
                  'distinct_W3': len(spaces), 'rank4_marked_W3': len(marked),
                  'rank4_scalar_marks': sum(len(entry['marks']) for entry in marked),
                  'all_quadratic_marked_W3': sum(entry['all_quadratic'] for entry in marked),
                  'coset_pair_multiplicities': dict(coset_multiplicities),
                  'marked_spaces': [{
                      'nonlinear_rref_hex': list(map(hex, entry['basis'])),
                      'polar_coset': entry['coset'],
                      'left': entry['left'], 'right': entry['right'],
                      'product_anf_hex': hex(entry['product']),
                      'all_quadratic': entry['all_quadratic'],
                      'marks': [{'scalar_anf_hex': hex(mark), 'polar': polar(mark, 4),
                                 'old_decoder': decoder}
                                for mark, decoder in sorted(entry['marks'].items())]}
                      for entry in sorted(marked, key=lambda e: e['basis'])]}
        cases.append(result)
        counts.update({k: v for k, v in result.items() if isinstance(v, int) and k != 'code'})
    return cases, all_spaces, counts


def lifted_groups(all_spaces):
    groups = {}
    controls_count = Counter()
    fresh1, fresh2 = 1 << 48, 1 << 192
    for scalar_space, entries in sorted(all_spaces.items()):
        all_quadratic = all(degree(v) <= 2 for v in scalar_space)
        if all_quadratic:
            controls_count['all_quadratic_distinct_W3_skipped'] += 1
            controls_count['all_quadratic_marks_skipped'] += len(entries[0]['marks'])
            continue
        basis = rows([*scalar_space, fresh1, fresh2])
        assert len(basis) == 5
        marks = set()
        source_ids = set()
        for entry in entries:
            _, wires = make_prefix(entry['code'], 8)
            product_table = combine(wires, entry['left']) & combine(wires, entry['right'])
            product = mobius(product_table, 8)
            assert product == entry['product']
            assert rows([nonlinear(mobius(wires[4], 8), 8),
                         nonlinear(mobius(wires[5], 8), 8), nonlinear(product, 8),
                         fresh1, fresh2]) == basis
            for scalar, decoder in entry['marks'].items():
                assert rank(scalar, 4) == 4 and degree(scalar) == 2
                q = scalar ^ fresh1 ^ fresh2
                assert degree(q) == 2 and rank(q, 8) == 8
                scalar_truth = product_table ^ combine(wires[4:], decoder)
                correction = (product ^ combine([mobius(v, 8) for v in wires[4:]], decoder)) & affine_mask(8)
                raw, _ = make_prefix(entry['code'], 8)
                actual = scalar_truth ^ truth(correction, 8) ^ (raw[4] & raw[5]) ^ (raw[6] & raw[7])
                assert actual == truth(q, 8)
                assert not reduce(q, basis)
                marks.add(polar(q, 8))
                controls_count['lifted_scalar_mark_witnesses_replayed'] += 1
                controls_count['lifted_witness_truth_rows'] += 256
            source_ids.add((entry['code'], entry['coset']))
        first = min(source_ids)
        assert basis not in groups
        groups[basis] = {'nonlinear_rref_hex': list(map(hex, basis)),
                         'marked_Q_polars': sorted(marks),
                         'source_spaces': len(source_ids),
                         'first_source': {'code': first[0], 'polar_coset': first[1]}}
    return [groups[key] for key in sorted(groups)], controls_count


def audit_producer(cases, frontier, inventory, producer_frontier):
    """Consume producer data only AFTER our independent full census exists."""
    assert inventory['status'] == 'pass'
    assert [case['code'] for case in inventory['cases']] == list(range(4))
    totals = Counter()
    accepted_sources = {}
    scalar_replays = 0
    for ours, theirs in zip(cases, inventory['cases']):
        code = ours['code']
        _, wires = make_prefix(code, 4)
        old_forms = [mobius(table, 4) for table in wires[4:]]
        old_basis = rows(nonlinear(form, 4) for form in old_forms)
        multiplicities = {int(key): value for key, value in ours['coset_pair_multiplicities'].items()}
        expected_counts = {
            'operand_pairs': ours['all_unordered_pairs'],
            'product_cosets': len(multiplicities),
            'redundant_product_cosets': int(0 in multiplicities),
            'admitted_product_cosets': ours['rank4_marked_W3'],
            'rank4_marks': ours['rank4_scalar_marks'],
            'all_quadratic_cosets': ours['all_quadratic_marked_W3'],
            'nonquadratic_cosets': ours['rank4_marked_W3'] - ours['all_quadratic_marked_W3']}
        assert all(theirs['counts'].get(key, 0) == value for key, value in expected_counts.items())
        totals.update(expected_counts)
        expected = {entry['polar_coset']: entry for entry in ours['marked_spaces']}
        seen = set()
        for entry in theirs['admitted']:
            key = entry['coset']
            assert type(key) is int and key in expected and key not in seen
            seen.add(key)
            assert entry['multiplicity'] == multiplicities[key]
            left, right = entry['left'], entry['right']
            assert type(left) is type(right) is int and 1 <= left <= right < 64
            product_table = combine(wires, left) & combine(wires, right)
            product = mobius(product_table, 4)
            assert entry['product'] == nonlinear(product, 4)
            assert key == reduce(nonlinear(product, 4), old_basis)
            basis = rows([*old_basis, nonlinear(product, 4)])
            assert list(map(hex, basis)) == expected[key]['nonlinear_rref_hex']
            all_quadratic = all(degree(value) <= 2 for value in basis)
            assert type(entry['all_quadratic_W3']) is bool
            assert entry['all_quadratic_W3'] == all_quadratic
            marks = set()
            for mark in entry['rank4_choices']:
                scalar = int(mark['scalar_anf_hex'], 0)
                decoder = mark['old_decoder']
                assert type(decoder) is int and 0 <= decoder < 4
                actual = product ^ combine(old_forms, decoder)
                assert scalar == nonlinear(actual, 4)
                assert degree(scalar) == 2 and rank(scalar, 4) == 4
                assert scalar not in marks and mark['polar'] == polar(scalar, 8)
                assert truth(scalar, 4) == product_table ^ combine(wires[4:], decoder) ^ truth(actual & affine_mask(4), 4)
                marks.add(scalar)
                scalar_replays += 1
            assert marks == {int(mark['scalar_anf_hex'], 0) for mark in expected[key]['marks']}
            if not all_quadratic:
                lifted_basis = rows([*basis, 1 << 48, 1 << 192])
                accepted_sources.setdefault(lifted_basis, set()).add((code, key))
        assert seen == set(expected)
    assert all(inventory['counts'].get(key, 0) == value for key, value in totals.items())
    expected_groups = {tuple(int(row, 0) for row in group['nonlinear_rref_hex']):
                       set(group['marked_Q_polars']) for group in frontier['groups']}
    seen = set()
    total_marks = 0
    for group in producer_frontier['groups']:
        basis = tuple(int(row, 0) for row in group['nonlinear_rref_hex'])
        assert basis == rows(basis) and basis in expected_groups and basis not in seen
        seen.add(basis)
        marks = group['marked_Q_polars']
        assert len(marks) == len(set(marks)) and set(marks) == expected_groups[basis]
        source = group['first_source']
        assert (source['code'], source['polar_coset']) in accepted_sources[basis]
        assert group['source_spaces'] == len(accepted_sources[basis])
        total_marks += len(marks)
    assert seen == set(expected_groups)
    assert producer_frontier['summary']['distinct_fixed_coordinate_W5_spaces'] == len(expected_groups)
    assert producer_frontier['summary']['union_marked_scalar_choices'] == total_marks
    return {'status': 'pass', 'all_per_code_cosets_and_every_scalar_mark_agree': True,
            'all_lifted_full_wire_spaces_and_Q_mark_sets_agree': True,
            'all_producer_actual_products_and_decoders_replayed': True,
            'producer_scalar_witness_truth_rows': 16 * scalar_replays,
            'compared_producer_counts': dict(totals), 'states': len(seen), 'Q_marks': total_marks}


def mutation_controls(cases, frontier, inventory, producer_frontier):
    mutations = {
        'drop_scalar_case': lambda a, b: a['cases'].pop(),
        'drop_admitted_coset': lambda a, b: a['cases'][1]['admitted'].pop(),
        'duplicate_admitted_coset': lambda a, b: a['cases'][1]['admitted'].append(copy.deepcopy(a['cases'][1]['admitted'][0])),
        'drop_scalar_mark': lambda a, b: a['cases'][1]['admitted'][0]['rank4_choices'].pop(),
        'alter_decoder': lambda a, b: a['cases'][1]['admitted'][0]['rank4_choices'][0].update(old_decoder=0),
        'alter_actual_product': lambda a, b: a['cases'][1]['admitted'][0].update(product=0),
        'alter_product_multiplicity': lambda a, b: a['cases'][1]['admitted'][0].update(multiplicity=0),
        'false_all_quadratic_flag': lambda a, b: a['cases'][1]['admitted'][0].update(all_quadratic_W3=True),
        'drop_lifted_state': lambda a, b: b['groups'].pop(),
        'duplicate_lifted_state': lambda a, b: b['groups'].append(copy.deepcopy(b['groups'][0])),
        'drop_Q_mark': lambda a, b: b['groups'][0]['marked_Q_polars'].pop(),
        'alter_first_source': lambda a, b: b['groups'][0]['first_source'].update(code=0)}
    outcomes = {}
    for name, mutate in mutations.items():
        a, b = copy.deepcopy(inventory), copy.deepcopy(producer_frontier)
        mutate(a, b)
        try:
            audit_producer(cases, frontier, a, b)
        except AssertionError:
            outcomes[name] = 'rejected-as-required'
        else:
            raise AssertionError(('invalid fixture accepted', name))
    return {'status': 'pass', 'rejected_mutations': outcomes,
            'scope': 'Deliberate corrupted in-memory fixtures, not research results.'}


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as handle:
        json.dump(value, handle, indent=2)
        handle.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--frontier-out', type=Path, required=True)
    parser.add_argument('--tsv-out', type=Path)
    parser.add_argument('--producer-inventory', type=Path)
    parser.add_argument('--producer-frontier', type=Path)
    args = parser.parse_args()
    tsv_path = args.tsv_out or args.frontier_out.with_suffix('.tsv')
    assert __debug__
    assert not any(path.exists() for path in (args.out, args.frontier_out, tsv_path))
    start = time.monotonic()
    control_report = controls()
    cases, all_spaces, counts = census()
    groups, lift_counts = lifted_groups(all_spaces)
    summary = {'status': 'pass', 'distinct_fixed_coordinate_W5_spaces': len(groups),
               'union_marked_scalar_choices': sum(len(group['marked_Q_polars']) for group in groups)}
    frontier = {'scope': 'r2=4,r3=4 three-gate prefix, two fresh disjoint products; all-quadratic W3 omitted only under a separate field lemma',
                'summary': summary, 'groups': groups}
    save(args.frontier_out, frontier)
    tsv_path.parent.mkdir(parents=True, exist_ok=True)
    with tsv_path.open('x') as handle:
        for index, group in enumerate(groups):
            source = group['first_source']
            handle.write(' '.join(map(str, [index, source['code'], source['polar_coset'], len(group['marked_Q_polars'])]))
                         + ' ' + ' '.join(group['nonlinear_rref_hex'])
                         + ' ' + ' '.join(map(str, group['marked_Q_polars'])) + '\n')
    report = {'status': 'pass', 'experiment_id': 'gf16-multiplicative-complexity',
              'experiment_revision': 1, 'algorithm': 'four-bit truth-table AND / Mobius, complete nonlinear wire spans, all scalar offsets, 256-input lift replay',
              'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'scope': frontier['scope'], 'controls': control_report, 'cases': cases,
              'counts': dict(counts), 'distinct_rank4_marked_W3': len(all_spaces),
              'lift_replay': dict(lift_counts), 'frontier_summary': summary,
              'frontier_sha256': hashlib.sha256(args.frontier_out.read_bytes()).hexdigest(),
              'tsv_sha256': hashlib.sha256(tsv_path.read_bytes()).hexdigest(),
              'scalar_equivalence_replacement_used': False,
              'all_quadratic_omission_requires_separate_field_lemma': True,
              'r2_below_four_covered': False, 'pair_continuations_tested': False,
              'external_peer_review': False, 'global_field_bound_claimed': False,
              'algorithm_seconds': time.monotonic() - start}
    assert bool(args.producer_inventory) == bool(args.producer_frontier)
    if args.producer_inventory:
        inventory = json.loads(args.producer_inventory.read_text())
        producer_frontier = json.loads(args.producer_frontier.read_text())
        report['producer_input_identities'] = [
            {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
            for path in (args.producer_inventory, args.producer_frontier)]
        report['producer_comparison'] = audit_producer(cases, frontier, inventory, producer_frontier)
        report['mutation_controls'] = mutation_controls(cases, frontier, inventory, producer_frontier)
    report['algorithm_seconds'] = time.monotonic() - start
    save(args.out, report)
    print(json.dumps({key: value for key, value in report.items() if key != 'cases'}, indent=2))


if __name__ == '__main__':
    main()
