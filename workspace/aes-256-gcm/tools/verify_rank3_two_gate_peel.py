"""Truth-table controls for the r4=6,r3=4 algebraic prefix reduction.

These small exhaustive normalized controls support the displayed identities;
they do not independently prove the global GF(16) lower bound or prior art.
"""
import argparse
from itertools import product
import hashlib
import json
from pathlib import Path
import sys
import time


def variable(n, i):
    return sum(((point >> i) & 1) << point for point in range(1 << n))


def combine(basis, selector):
    result = 0
    for index, value in enumerate(basis):
        if selector >> index & 1:
            result ^= value
    return result


def rows(values):
    pivots = {}
    for value in values:
        while value:
            bit = value.bit_length() - 1
            if bit not in pivots:
                pivots[bit] = value
                break
            value ^= pivots[bit]
    for low in sorted(pivots):
        for high in pivots:
            if high > low and pivots[high] >> low & 1:
                pivots[high] ^= pivots[low]
    return tuple(pivots[bit] for bit in sorted(pivots))


def anf(truth, n):
    values = [(truth >> point) & 1 for point in range(1 << n)]
    for bit in range(n):
        for point in range(1 << n):
            if point >> bit & 1:
                values[point] ^= values[point ^ (1 << bit)]
    return values


def degree(truth, n):
    return max((point.bit_count() for point, bit in enumerate(anf(truth, n))
                if bit), default=0)


def polar_rank(truth, n):
    coefficients = anf(truth, n)
    return len(rows(sum(coefficients[(1 << i) | (1 << j)] << j
                        for j in range(n) if i != j) for i in range(n)))


def translate(truth, mapping):
    return sum(((truth >> old_point) & 1) << new_point
               for new_point, old_point in enumerate(mapping))


def lift4(truth):
    return sum(truth << (16 * block) for block in range(16))


def controls():
    one = (1 << 16) - 1
    a, b, z, w = [variable(4, i) for i in range(4)]
    p, h = a & b, a & b & z
    affine3 = [one, a, b, z]
    affine4 = affine3 + [w]
    two_forms = [combine([one, a, b, p], mask) for mask in range(16)]
    assert all(degree(f, 4) <= 2 for f in two_forms)

    # A two-fresh quadratic product must have both old functions affine.
    two_fresh = quadratic_two_fresh = rank4_two_fresh = 0
    for left_old, right_old, decoder in product(two_forms, two_forms, range(2)):
        gate = (z ^ left_old) & (w ^ right_old)
        scalar = gate ^ (p if decoder else 0)
        quadratic = degree(scalar, 4) <= 2
        assert quadratic == (degree(left_old, 4) <= 1
                             and degree(right_old, 4) <= 1)
        if quadratic:
            assert degree(gate, 4) <= 2
            quadratic_two_fresh += 1
            rank4_two_fresh += polar_rank(scalar, 4) == 4
        two_fresh += 1

    # All GL(2,2) operand changes, all allowed local output shifts,
    # all first-product constants, and every nonlinear old factor F.
    matrices = [(u, v) for u in range(1, 4) for v in range(1, 4) if u != v]
    canonical_old = rows(affine3 + [p, h])
    normalizations = 0
    for ca, cb, factor_mask, other_mask, matrix, shift in product(
            range(2), range(2), range(8, 16), range(16), matrices, range(3)):
        first = (a ^ (one if ca else 0)) & (b ^ (one if cb else 0))
        factor = two_forms[factor_mask]
        other = two_forms[other_mask]
        old_operands = [z ^ other, factor]
        u, v = [combine(old_operands, mask) for mask in matrix]
        second = u & v
        if shift == 1:
            second ^= u
        elif shift == 2:
            second ^= v
        # F=ab+s*a+t*b+c; substitute a=a'+t,b=b'+s.
        s = factor_mask >> 1 & 1
        t = factor_mask >> 2 & 1
        mapping = [point ^ t ^ (s << 1) for point in range(16)]
        moved = [translate(f, mapping) for f in affine3 + [first, second]]
        assert rows(moved) == canonical_old
        normalizations += 1

    old_basis = affine3 + [p, h]
    old_forms = [combine(old_basis, mask) for mask in range(64)]
    affine_forms = [combine(affine3, mask) for mask in range(16)]
    affine8 = [(1 << 256) - 1] + [variable(8, i) for i in range(8)]
    uv = variable(8, 4) & variable(8, 5)
    xy = variable(8, 6) & variable(8, 7)
    third_cases = rank4_decoders = full_reorders = 0
    for factor_mask, other_mask in product(range(16), range(64)):
        factor, other = affine_forms[factor_mask], old_forms[other_mask]
        ell = factor ^ (one if factor_mask & 1 else 0)
        raw_other = combine(affine3, other_mask & 15)
        gate = factor & (w ^ other)
        mapping = [point ^ (((raw_other >> point) & 1) << 3)
                   for point in range(16)]
        moved_gate = translate(gate, mapping)
        ell_w = ell & w
        assert rows(affine4 + [p, h, moved_gate]) == rows(affine4 + [p, h, ell_w])
        assert (ell & p) == ((p if ((factor_mask >> 1 ^ factor_mask >> 2) & 1)
                             else 0) ^ (h if factor_mask >> 3 & 1 else 0))
        assert (ell & h) == (h if ((factor_mask >> 1 ^ factor_mask >> 2
                                  ^ factor_mask >> 3) & 1) else 0)
        for decoder in range(4):
            scalar = gate ^ (p if decoder & 1 else 0) ^ (h if decoder & 2 else 0)
            if degree(scalar, 4) > 2 or polar_rank(scalar, 4) != 4:
                continue
            moved_scalar = translate(scalar, mapping)
            assert factor_mask >> 3 & 1
            affine_correction = moved_scalar ^ p ^ ell_w
            assert degree(affine_correction, 4) <= 1
            original_space = affine8 + [lift4(p), lift4(h), lift4(moved_gate), uv, xy]
            reordered_space = affine8 + [lift4(p), lift4(ell_w), uv, xy, lift4(p & z)]
            assert rows(original_space) == rows(reordered_space)
            target = lift4(moved_scalar) ^ uv ^ xy
            first_four_decode = lift4(p ^ ell_w ^ affine_correction) ^ uv ^ xy
            assert target == first_four_decode
            assert degree(target, 8) == 2 and polar_rank(target, 8) == 8
            rank4_decoders += 1
            full_reorders += 1
        third_cases += 1

    # An actual cubic prefix with a rank-four scalar: rejecting it as
    # nonquadratic would make a later complete scalar census unsound.
    c, d = z, w
    second = d & (c ^ p)
    third = (a ^ d) & (b ^ c ^ p)
    scalar = second ^ third
    assert scalar == ((a & c) ^ (b & d))
    assert [degree(f, 4) for f in (p, second, third)] == [2, 3, 3]
    assert polar_rank(scalar, 4) == polar_rank(scalar ^ p, 4) == 4

    return {
        "status": "pass",
        "scope": "Normalized r2=2/r2=3 algebraic identities and full W5 reorder controls only; no global GF16 lower bound or priority claim.",
        "two_fresh_product_decoder_cases": two_fresh,
        "two_fresh_quadratic_decoders": quadratic_two_fresh,
        "two_fresh_rank4_decoders": rank4_two_fresh,
        "r2_3_W2_translation_controls": normalizations,
        "r2_3_third_product_cases": third_cases,
        "r2_3_rank4_decoders": rank4_decoders,
        "r2_3_full_256_row_W5_reorders": full_reorders,
        "nonlinear_r2_4_counterexample_truth_rows": 16,
        "independence": "Standalone truth-table/Mobius code; reviewed algebra remains a separate mathematical dependency, not external review or formalization.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error("assertions must remain enabled")
    if args.out.exists():
        parser.error("output already exists; use a fresh path")
    started = time.perf_counter()
    result = controls()
    result.update({"experiment_id": "gf16-multiplicative-complexity",
                   "experiment_revision": 1,
                   "argv": sys.argv,
                   "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   "software_wall_seconds": time.perf_counter() - started})
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
