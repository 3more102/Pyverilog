"""An uppercase unknown digit is legal in a signed binary literal."""
import os
import subprocess
import tempfile
import unittest

from pyverilog.vparser.parser import VerilogParser
from pyverilog.ast_code_generator.codegen import ASTCodeGenerator


class SignedBinaryLeadingXTest(unittest.TestCase):
    def test_parser_codegen_and_native_bits(self):
        cases = [
            ("8'sbX0010101", "x0010101"),
            ("8'SBX1010101", "x1010101"),
            ("8'sBX_11_0000", "x110000"),
            ("8'SbX0000000", "x0000000"),
            ("8'sbx0010101", "x0010101"),
            ("8'bX1010101", "x1010101"),
            ("8'sbZ0010101", "z0010101"),
            ("8'sb10010101", "10010101"),
        ]
        with tempfile.TemporaryDirectory() as folder:
            parser = VerilogParser(outputdir=folder)
            for i, (literal, expected) in enumerate(cases):
                with self.subTest(literal=literal):
                    src = "module test; initial begin $display(\"%%b\", %s); end endmodule" % literal
                    ast = parser.parse(src)
                    code = ASTCodeGenerator().visit(ast)
                    path = os.path.join(folder, 'test.v')
                    binary = os.path.join(folder, 'sim')
                    with open(path, 'w') as stream:
                        stream.write(code)
                    result = subprocess.run(['iverilog', '-g2012', '-s', 'test',
                                             '-o', binary, path], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    actual = subprocess.run(['vvp', binary], capture_output=True,
                                            check=True, text=True).stdout.strip()
                    # Leading x fills the declared width when short.
                    expected = expected.rjust(8, expected[0])
                    self.assertEqual(actual, expected)
