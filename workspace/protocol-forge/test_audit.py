import copy
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from audit import check_trace, equivalent
from portable import EXP,verify


class Evidence(unittest.TestCase):
    def test_changed_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'evidence'
            shutil.copytree(EXP/'evidence',path)
            target=path/'train-result.json'
            target.write_bytes(target.read_bytes()+b' ')
            with self.assertRaisesRegex(ValueError,'changed'):
                verify(path)

    def test_forged_output_even_with_new_digest(self):
        import gzip
        with gzip.open(EXP/'evidence/rtl-pins.jsonl.gz','rt') as src:
            row=json.loads(next(src))
        check_trace(row)
        pins=bytearray.fromhex(row['levels'])
        pins[len(pins)//2]^=2
        row.update(levels=pins.hex(),pins_sha256=hashlib.sha256(pins).hexdigest())
        with self.assertRaises(ValueError):
            check_trace(row)

    def test_delayed_difference(self):
        a=dict(cuts=[1,2,3],rules=[[1,1,4,2] for _ in range(8)])
        b=copy.deepcopy(a)
        b['rules'][6][1]=3
        with self.assertRaisesRegex(ValueError,'inequivalent'):
            equivalent(a,b)
