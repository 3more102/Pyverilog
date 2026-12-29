import tempfile
import unittest

from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser.parser import VerilogParser


class CompactTokenTest(unittest.TestCase):
    def test_del_space_keeps_significant_whitespace(self):
        fixtures = [
            r'module m; parameter \W.a = 8; wire [\W.a -1:0] q; endmodule',
            r'module m; parameter \W.a = 8; reg [7:0] q [0:\W.a -1]; endmodule',
            r'module m; parameter \W.a = 8; wire [7:0] q; wire [7:0] y; assign y = q[\W.a -1:0]; endmodule',
            r'module m; integer \i.a ; initial for(\i.a =0; \i.a <5; \i.a =\i.a +1) begin end endmodule',
            'module m; integer i; initial for(i="A B";i<4;i=i+1) begin end endmodule',
            'module m; integer i; initial for(i=0;i<4;i=i+1) begin end endmodule',
        ]
        with tempfile.TemporaryDirectory() as tmp:
            parser = VerilogParser(outputdir=tmp, debug=False)
            codegen = ASTCodeGenerator()
            for source in fixtures:
                with self.subTest(source=source):
                    ast = parser.parse(source)
                    generated = codegen.visit(ast)
                    reparsed = parser.parse(generated)
                    self.assertEqual(ast, reparsed)
