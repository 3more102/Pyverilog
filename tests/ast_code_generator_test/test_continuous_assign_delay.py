
import pytest

from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser.ast import Assign
from pyverilog.vparser.parser import VerilogParser


@pytest.mark.parametrize("delay", ["#3", "#0", "#1.5", "#(D)", "#(D+2)", ""])
def test_continuous_assignment_delay_roundtrip(tmp_path, delay):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    source = "module m(input a, output y); parameter D = 2; assign %s y = a; endmodule" % delay
    ast = parser.parse(source)
    before = next(node for node in ast.description.definitions[0].items if isinstance(node, Assign))
    output = ASTCodeGenerator().visit(ast)
    after = next(node for node in parser.parse(output).description.definitions[0].items if isinstance(node, Assign))
    assert after.ldelay == before.ldelay
    assert after.left == before.left
    assert after.right == before.right
