"""Constant references retain the width of their declared packed range."""
import os
import tempfile
import unittest

from pyverilog.dataflow.dataflow_analyzer import VerilogDataflowAnalyzer
from pyverilog.dataflow.optimizer import VerilogDataflowOptimizer


class AscendingParameterWidthTest(unittest.TestCase):
    def check_range(self, left, right, width):
        source = """
module TOP(output [15:0] out);
    localparam [%d:%d] P = %d'h1;
    localparam Q = {4'hB, P};
    assign out = Q;
endmodule
""" % (left, right, width)
        with tempfile.TemporaryDirectory() as directory:
            name = os.path.join(directory, 'test.v')
            with open(name, 'w') as stream:
                stream.write(source)
            analyzer = VerilogDataflowAnalyzer([name], 'TOP')
            analyzer.generate()
            optimizer = VerilogDataflowOptimizer(analyzer.getTerms(), analyzer.getBinddict())
            optimizer.resolveConstant()
            constants = {str(key): value for key, value in optimizer.getConstlist().items()}
            q = constants['TOP.Q']
            self.assertEqual(q.width, width + 4)
            self.assertEqual(q.value, (0xB << width) | 1)

    def test_ascending_zero_based(self):
        self.check_range(0, 7, 8)

    def test_ascending_offset(self):
        self.check_range(5, 9, 5)

    def test_descending_control(self):
        self.check_range(9, 5, 5)

    def test_single_bit_control(self):
        self.check_range(3, 3, 1)
