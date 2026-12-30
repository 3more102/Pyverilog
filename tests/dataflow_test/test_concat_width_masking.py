import unittest

from pyverilog.dataflow.dataflow import DFConcat, DFOperator, DFEvalValue
from pyverilog.dataflow.optimizer import VerilogOptimizer


class ConcatWidthMaskingTests(unittest.TestCase):
    def test_negative_lower_operand(self):
        opt = VerilogOptimizer({})
        node = DFConcat((DFEvalValue(3, 4), DFOperator((DFEvalValue(1, 4),), "Uminus")))
        result = opt.optimizeConstant(node)
        self.assertEqual((result.value, result.width), (0x3f, 8))

    def test_negative_upper_operand(self):
        opt = VerilogOptimizer({})
        node = DFConcat((DFEvalValue(-1, 4), DFEvalValue(3, 4)))
        result = opt.optimizeConstant(node)
        self.assertEqual((result.value, result.width), (0xf3, 8))

    def test_overflowing_lower_subexpression(self):
        opt = VerilogOptimizer({})
        node = DFConcat((DFEvalValue(2, 3), DFOperator((DFEvalValue(7, 3), DFEvalValue(2, 3)), "Plus")))
        result = opt.optimizeConstant(node)
        self.assertEqual((result.value, result.width), (0b010001, 6))

    def test_mixed_width_valid_operands(self):
        opt = VerilogOptimizer({})
        node = DFConcat((DFEvalValue(3, 2), DFEvalValue(0, 1), DFEvalValue(2, 3)))
        result = opt.optimizeConstant(node)
        self.assertEqual((result.value, result.width), (0b110010, 6))
