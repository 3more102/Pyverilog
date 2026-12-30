"""Roundtrip grouped parameter declarations and literals in module headers."""
import pytest

from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser.parser import VerilogParser
from pyverilog.vparser import ast


@pytest.fixture(scope="module")
def parser(tmp_path_factory):
    return VerilogParser(outputdir=str(tmp_path_factory.mktemp("parser")), debug=False)


@pytest.mark.parametrize("header, expected", [
    ('parameter A = 1, B = 2', ['1', '2']),
    ('parameter [7:0] A = 8, B = 9, parameter C = 3', ['8', '9', '3']),
    ('parameter signed [7:0] A = 3, B = 7', ['3', '7']),
    ('parameter A = "a;b"', ['a;b']),
    ('parameter A = ";;", B = ";"', [';;', ';']),
    ('parameter A = 1, parameter B = 2', ['1', '2']),
    ('parameter A = "plain"', ['plain']),
])
def test_parameter_header_roundtrip(parser, header, expected):
    source = 'module m #(' + header + ') (); endmodule'
    tree = parser.parse(source)
    generated = ASTCodeGenerator().visit(tree)
    replay = parser.parse(generated)
    original = tree.description.definitions[0].paramlist
    restored = replay.description.definitions[0].paramlist
    def params(paramlist):
        return [node for decl in paramlist.params for node in decl.list]
    left, right = params(original), params(restored)
    assert len(left) == len(right) == len(expected)
    for a, b, value in zip(left, right, expected):
        assert (a.name, a.signed, a.width) == (b.name, b.signed, b.width)
        assert a.value.var.value == b.value.var.value == value


def test_explicit_ast_parameter():
    node = ast.Paramlist([ast.Parameter('P', ast.Rvalue(ast.StringConst('x;y')))])
    assert ASTCodeGenerator().visit(node) == 'parameter P = "x;y"'
