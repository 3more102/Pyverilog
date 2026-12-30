"""A signed sized literal contributes its declared width to concatenation."""
import os
import tempfile
import unittest

from pyverilog.dataflow.dataflow_analyzer import VerilogDataflowAnalyzer
from pyverilog.dataflow.optimizer import VerilogDataflowOptimizer


class SignedLiteralConcatWidthTest(unittest.TestCase):
    def test_concat_constants(self):
        cases = [
            ("5'sb10101", 5, 21), ("7'so123", 7, 83),
            ("8'sd200", 8, 200), ("9'sh1A5", 9, 421),
            ("6'SB10_1101", 6, 45), ("10'SH1_FF", 10, 511),
            ("5'b10101", 5, 21), ("8'd200", 8, 200),
        ]
        source = "module TOP;\n" + "\n".join(
            "localparam Q%d = {4'hA, %s};" % (i, literal)
            for i, (literal, _, _) in enumerate(cases)) + "\nendmodule\n"
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'test.v')
            with open(path, 'w') as stream:
                stream.write(source)
            analyzer = VerilogDataflowAnalyzer([path], 'TOP')
            analyzer.generate()
            optimizer = VerilogDataflowOptimizer(analyzer.getTerms(),
                                                  analyzer.getBinddict())
            optimizer.resolveConstant()
            constants = {str(k): v for k, v in optimizer.getConstlist().items()}
            for i, (literal, width, value) in enumerate(cases):
                with self.subTest(literal=literal):
                    result = constants['TOP.Q%d' % i]
                    self.assertEqual(result.width, width + 4)
                    self.assertEqual(result.value, (0xA << width) | value)
