"""Integer function return types retain their signed semantics."""

import pytest

from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser import ast
from pyverilog.vparser.parser import VerilogParser


@pytest.mark.parametrize("decl,expected", [
    ("integer", "integer"),
    ("[31:0]", "[31:0]"),
    ("[7:0]", "[7:0]"),
    ("", "[0:0]"),
])
def test_function_return_declaration(tmp_path, decl, expected):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    source = """module m;
      function %s f;
      input a;
      begin f = -1; end
      endfunction
      localparam P = f(0) < 0;
      endmodule""" % decl
    tree = parser.parse(source)
    function = tree.description.definitions[0].items[0]
    assert isinstance(function, ast.Function)
    generated = ASTCodeGenerator().visit(tree)
    assert "function %s f;" % expected in generated
    again = parser.parse(generated)
    new_function = again.description.definitions[0].items[0]
    assert function == new_function


def test_manually_constructed_width_remains_vector():
    function = ast.Function("f", ast.Width(ast.IntConst("31"), ast.IntConst("0")), ())
    assert ASTCodeGenerator().visit(function).lstrip().startswith("function [31:0] f;")
