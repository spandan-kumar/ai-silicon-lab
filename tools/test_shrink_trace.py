from shrink_trace import minimize
import unittest


class ShrinkTests(unittest.TestCase):
    def test_one_minimal(self):
        def fail(t):
            return 11 in t and 67 in t or 66 in t and 33 in t
        result = minimize(range(100), fail)
        self.assertTrue(fail(result))
        for i in range(len(result)):
            self.assertFalse(fail(result[:i]+result[i+1:]))

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            minimize([1,2,3],lambda t: False)
        with self.assertRaises(ZeroDivisionError):
            minimize([1,2,3],lambda t: 1/0)

    def test_not_repeatable(self):
        responses = iter([True,False])
        with self.assertRaises(RuntimeError):
            minimize([1],lambda t: next(responses))
