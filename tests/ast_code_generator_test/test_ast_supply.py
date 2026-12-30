"""Power and ground net declarations survive AST code generation."""

import pytest

from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser import ast
from pyverilog.vparser.parser import VerilogParser


@pytest.mark.parametrize("decl,expected", [
    ("supply0 gnd;", ("supply0 gnd;",)),
    ("supply1 vdd;", ("supply1 vdd;",)),
    ("supply1 [3:0] vdd;", ("supply1 [3:0] vdd;",)),
    ("supply0 signed [3:0] gnd;", ("supply0 signed [3:0] gnd;",)),
    ("supply0 a,b; supply1 c,d;", ("supply0 a;", "supply0 b;", "supply1 c;", "supply1 d;")),
])
def test_supply_roundtrip(tmp_path, decl, expected):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    tree = parser.parse("module m; %s endmodule" % decl)
    def supplies(tree):
        return [item for decl in tree.description.definitions[0].items for item in decl.list]
    old = supplies(tree)
    assert all(isinstance(x, ast.Supply) for x in old)
    out = ASTCodeGenerator().visit(tree)
    assert all(line in out for line in expected)
    assert old == supplies(parser.parse(out))


def test_wire_control(tmp_path):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    tree = parser.parse("module m; wire signed [2:0] x; endmodule")
    assert "wire signed [2:0] x;" in ASTCodeGenerator().visit(tree)
