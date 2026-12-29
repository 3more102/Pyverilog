import itertools
import tempfile
import unittest

from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser.parser import VerilogParser


class ForOptionalHeaderTest(unittest.TestCase):
    def test_for_optional_header_parts(self):
        with tempfile.TemporaryDirectory() as tmp:
            parser = VerilogParser(outputdir=tmp, debug=False)
            for init, cond, step in itertools.product(
                    ("", "i=0"), ("", "i<5"), ("", "i=i+1")):
                with self.subTest(init=init, cond=cond, step=step):
                    source = "module m; integer i; initial for(%s;%s;%s) i=0; endmodule" % (
                        init, cond, step)
                    generated = ASTCodeGenerator().visit(parser.parse(source))
                    loop = parser.parse(generated).description.definitions[0].items[1].statement
                    self.assertEqual(loop.pre is not None, bool(init))
                    self.assertEqual(loop.cond is not None, bool(cond))
                    self.assertEqual(loop.post is not None, bool(step))
