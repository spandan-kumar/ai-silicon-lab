"""Repeat blind discovery, optionally building both RTLs, without downloading a PDK."""
import argparse
import json
from verify import saved
from score import discover
from replay import simulate, CHIPS, HERE


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rtl", action="store_true")
    args = parser.parse_args()
    observed = json.loads(json.dumps(discover()))
    expected = saved("scan")
    if observed != expected:
        raise SystemExit("changed discovery: " + str([n for n in expected if observed.get(n)!=expected[n]]))
    print("All 23 devices reproduced, including reset counts and transcript digests")
    if args.rtl:
        for chip in CHIPS:
            traces = simulate(observed, chip, HERE/chip/"candidate.v")
            if traces != saved("rtl")[chip]:
                raise SystemExit("changed RTL output: "+chip)
            print(chip,"all RTL captures reproduced")
