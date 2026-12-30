"""Strength reduction must recognize exact powers of two, not rounded logs."""
import os
import tempfile
import unittest

from pyverilog.dataflow.dataflow_analyzer import VerilogDataflowAnalyzer
from pyverilog.dataflow.optimizer import VerilogOptimizer
from pyverilog.dataflow.dataflow import DFEvalValue, DFOperator


class PowerOfTwoReductionTest(unittest.TestCase):
    def test_optimizer_on_verilog_source(self):
        source = """
module TOP(input [63:0] x, output [127:0] a,b,c,d,e,f);
assign a = x * 64'd1152921504606846977;
assign b = 64'd1152921504606846975 * x;
assign c = x / 64'd1152921504606846977;
assign d = x * 64'd1152921504606846976;
assign e = 64'd1152921504606846976 * x;
assign f = x / 64'd1152921504606846976;
endmodule
"""
        with tempfile.TemporaryDirectory() as directory:
            filename = os.path.join(directory, 'test.v')
            with open(filename, 'w') as stream:
                stream.write(source)
            analyzer = VerilogDataflowAnalyzer([filename], 'TOP')
            analyzer.generate()
            optimizer = VerilogOptimizer(analyzer.getTerms())
            binds = {str(k): optimizer.optimize(v[0].tree)
                     for k, v in analyzer.getBinddict().items()}
            for name, operator in [('a', 'Times'), ('b', 'Times'), ('c', 'Divide')]:
                with self.subTest(name=name):
                    self.assertEqual(binds['TOP.' + name].operator, operator)
            for name, operator in [('d', 'Sll'), ('e', 'Sll'), ('f', 'Sra')]:
                with self.subTest(name=name):
                    node = binds['TOP.' + name]
                    self.assertEqual(node.operator, operator)
                    self.assertEqual(node.nextnodes[1].value, 60)
