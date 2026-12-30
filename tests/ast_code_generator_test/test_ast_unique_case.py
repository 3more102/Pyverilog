"""Roundtrip unique case statements without dropping their qualifier."""
import pytest
from pyverilog.vparser import ast
from pyverilog.vparser.parser import VerilogParser
from pyverilog.ast_code_generator.codegen import ASTCodeGenerator


@pytest.fixture(scope="module")
def parser(tmp_path_factory):
    return VerilogParser(outputdir=str(tmp_path_factory.mktemp("parser")), debug=False)


@pytest.mark.parametrize("comp,branches", [
    ("sel", "0: y = 1; 1: y = 0; default: y = 2;"),
    ("sel", "0, 1: y = 3; default: begin y = 0; end"),
    ("(sel+1)", "0: y = 1; default: y = 2;"),
    ("sel", "0: y = 0; 1: y = 1; 2: y = 2; 3: y = 3;"),
])
def test_unique_case_roundtrip(parser, comp, branches):
    source = "module m(input [1:0] sel, output reg [1:0] y); always @* unique case (%s) %s endcase endmodule" % (comp, branches)
    parsed = parser.parse(source)
    generated = ASTCodeGenerator().visit(parsed)
    assert "unique case(" in generated
    reparsed = parser.parse(generated)
    a = parsed.description.definitions[0].items[0].statement
    b = reparsed.description.definitions[0].items[0].statement
    assert type(a) is ast.UniqueCaseStatement
    assert type(b) is ast.UniqueCaseStatement
    assert a == b


def test_plain_case_unqualified(parser):
    source = "module m(input sel, output reg y); always @* case(sel) 0: y=0; default: y=1; endcase endmodule"
    first = parser.parse(source)
    generated = ASTCodeGenerator().visit(first)
    assert "unique" not in generated
    assert type(parser.parse(generated).description.definitions[0].items[0].statement) is ast.CaseStatement
