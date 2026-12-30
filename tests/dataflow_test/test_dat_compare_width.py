"""Regression for self-determined one-bit comparison and logical results."""
import operator
import unittest

from pyverilog.dataflow.dataflow import DFConcat, DFEvalValue, DFOperator
from pyverilog.dataflow.optimizer import VerilogOptimizer

OPS = {
    'LessThan': operator.lt, 'GreaterThan': operator.gt,
    'LessEq': operator.le, 'GreaterEq': operator.ge,
    'Eq': operator.eq, 'NotEq': operator.ne,
    'Eql': operator.eq, 'NotEql': operator.ne,
    'Land': lambda a, b: bool(a) and bool(b),
    'Lor': lambda a, b: bool(a) or bool(b),
}


class TestComparisonWidth(unittest.TestCase):
    def test_less_equal_get_width(self):
        opt = VerilogOptimizer({})
        operands = (DFEvalValue(2, 8), DFEvalValue(3, 12))
        self.assertEqual(opt.getWidth(DFOperator(operands, 'LessEq')), 1)

    def test_comparison_and_logical_folding(self):
        opt = VerilogOptimizer({})
        for op, fn in OPS.items():
            for a, b in ((0, 0), (0, 5), (3, 0), (3, 4), (4, 3)):
                with self.subTest(op=op, a=a, b=b):
                    expr = DFOperator((DFEvalValue(a, 8), DFEvalValue(b, 12)), op)
                    self.assertEqual(opt.getWidth(expr), 1)
                    result = opt.optimizeConstant(expr)
                    self.assertEqual((result.value, result.width), (int(fn(a, b)), 1))

    def test_concat_uses_one_comparison_bit(self):
        opt = VerilogOptimizer({})
        expr = DFConcat((DFEvalValue(3, 2),
                         DFOperator((DFEvalValue(17, 8), DFEvalValue(20, 8)), 'LessEq'),
                         DFEvalValue(2, 2)))
        result = opt.optimizeConstant(expr)
        self.assertEqual((result.value, result.width), (30, 5))

    def test_noncomparison_width_unchanged(self):
        opt = VerilogOptimizer({})
        expr = DFOperator((DFEvalValue(1, 8), DFEvalValue(2, 12)), 'Plus')
        self.assertEqual(opt.getWidth(expr), 12)
        result = opt.optimizeConstant(expr)
        self.assertEqual((result.value, result.width), (3, 12))


if __name__ == '__main__':
    unittest.main()
