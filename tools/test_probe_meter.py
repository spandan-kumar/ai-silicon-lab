import unittest
from probe_meter import ProbeMeter, BudgetExceeded


class TestMeter(unittest.TestCase):
    def test_limits_before_dispatch(self):
        calls = []
        def capture(bits):
            calls.append(bits)
            return bytes(bits)
        p = ProbeMeter(capture,max_calls=2,max_ticks=3)
        p([1])
        with self.assertRaises(BudgetExceeded):
            p([2,3,4])
        p([2,3])
        with self.assertRaises(BudgetExceeded):
            p([])
        self.assertEqual(calls,[[1],[2,3]])
        self.assertEqual((p.calls,p.ticks,p.longest),(2,3,2))

    def test_segmentation_and_replies_change_hash(self):
        def run(words, reply=bytes):
            m = ProbeMeter(reply,max_calls=3,max_ticks=10)
            for w in words:
                m(w)
            return m.report()["sha256"]
        self.assertNotEqual(run([[1,1]]),run([[1],[1]]))
        self.assertNotEqual(run([[1,1]]),run([[1,1]],lambda x:bytes(len(x))))
        self.assertEqual(run([[1,2],[3]]),run([[1,2],[3]]))

    def test_bad_capture_costs_budget(self):
        for bad in [bytes([4]), bytes(), [0]]:
            m = ProbeMeter(lambda _:bad,max_calls=1,max_ticks=1,allowed={0})
            with self.assertRaises(ValueError):
                m([1])
            self.assertEqual(m.ticks,1)
