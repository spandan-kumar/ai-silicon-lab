import unittest
from verify import audit, saved
from discover import guard


class Checkpoint(unittest.TestCase):
    def test_corruption(self):
        for kind in ("sample", "table", "missing", "image"):
            records, rtl, mapping = (saved(n) for n in ("scan","rtl","map"))
            b = rtl["packed"]["memory-bank"]
            if kind=="sample":
                t = b["traces"][0]
                t["output"] = "02"+t["output"][2:]
            if kind=="table":
                records["memory-bank"]["refined"]["rows"][0][0][1] = 3
            if kind=="missing":
                del rtl["packed"]["memory-bank"]
            if kind=="image":
                b["commands"][1] ^= 1
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                audit(records,rtl,rtl,mapping)

    def test_explicit_capacity(self):
        record = saved("scan")
        for name in ["memory-parity","memory-pair","memory-triplet","memory-octet"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                guard.compress(record[name]["refined"]["rows"])

    def test_tour(self):
        for phase, events in guard.challenges():
            if phase=="tour":
                widths = [w for w,g in events]
                self.assertEqual(len(set(zip(widths,widths[1:]))), 63**2)
