"""Real variable declarations retain every identifier."""
import pytest
from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser import ast
from pyverilog.vparser.parser import VerilogParser


@pytest.mark.parametrize("names", [("channel",), ("sample", "average"), ("x", "y", "z")])
def test_real_declaration_names(tmp_path, names):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    source = "module m; real %s; endmodule" % ", ".join(names)
    tree = parser.parse(source)
    decl = tree.description.definitions[0].items[0]
    assert all(isinstance(item, ast.Real) for item in decl.list)
    assert tuple(item.name for item in decl.list) == names
    generated = ASTCodeGenerator().visit(tree)
    for name in names:
        assert "real %s;" % name in generated
    reparsed = parser.parse(generated)
    assert tuple(item.list[0].name for item in reparsed.description.definitions[0].items) == names


def test_integer_and_wire_controls(tmp_path):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    source = "module m; integer x, y; wire w; endmodule"
    tree = parser.parse(source)
    decls = tree.description.definitions[0].items
    assert [node.name for decl in decls for node in decl.list] == ["x", "y", "w"]
