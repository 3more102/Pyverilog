import tempfile

import pytest

from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser.parser import VerilogParser


@pytest.fixture(scope="module")
def parser():
    with tempfile.TemporaryDirectory() as tmp:
        yield VerilogParser(outputdir=tmp, debug=False)


@pytest.mark.parametrize("expr,expected", [
    ("f(2)", "#(f(2))"),
    ("$clog2(8)", "#($clog2(8))"),
    ("{2'b01,2'b10}", "#({ 2'b01, 2'b10 })"),
    ("arr[0]", "#(arr[0])"),
    ("d+2", "#(d + 2)"),
    ("d", "#d"),
    ("3", "#3"),
    ("1.25", "#1.25"),
])
def test_delay_control_expression_roundtrip(parser, expr, expected):
    source = """
module m;
parameter d=3;
reg [3:0] arr[0:1];
integer a;
function [7:0] f;
input [7:0] x;
begin f=x; end
endfunction
initial begin #(%s); a = #(%s) 5; end
endmodule
""" % (expr, expr)
    generator = ASTCodeGenerator()
    output = generator.visit(parser.parse(source))
    assert expected + ";" in output
    assert "a = " + expected + " 5;" in output
    assert generator.visit(parser.parse(output)) == output
