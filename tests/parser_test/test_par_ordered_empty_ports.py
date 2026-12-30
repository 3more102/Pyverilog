"""Ordered Verilog port connections can include omitted positions."""
import itertools

import pytest

from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser.parser import VerilogParser, ParseError


@pytest.fixture(scope="module")
def parser(tmp_path_factory):
    return VerilogParser(outputdir=str(tmp_path_factory.mktemp("ports")), debug=False)


def port_values(parser, body):
    ast = parser.parse("module top; " + body + " endmodule")
    return [
        [(port.portname, str(port.argname) if port.argname is not None else None)
         for port in inst.portlist]
        for item in ast.description.definitions[0].items
        for inst in item.instances
    ], ast


@pytest.mark.parametrize("sequence", [
    (None, "a"), ("a", None), ("a", None, "c"),
    (None, None), (None, "b", None, "d", None),
    ("a", "b"), (), ("a",),
])
def test_ordered_empty_positions_preserved(parser, sequence):
    text = "leaf inst(" + ",".join(s or "" for s in sequence) + ");"
    expected = [[(None, name) for name in sequence]]
    ports, ast = port_values(parser, text)
    assert ports == expected
    regenerated = ASTCodeGenerator().visit(ast)
    second = parser.parse(regenerated)
    inst = second.description.definitions[0].items[0].instances[0]
    assert [(p.portname, str(p.argname) if p.argname is not None else None)
            for p in inst.portlist] == expected[0]


def test_multiple_instances_and_named_empty_control(parser):
    ports, _ = port_values(parser, "leaf a(x,,z), b(,y), c(); leaf d(.x(),.z(z));")
    assert ports == [
        [(None, "x"), (None, None), (None, "z")],
        [(None, None), (None, "y")], [], [("x", None), ("z", "z")],
    ]


@pytest.mark.parametrize("mixed", [".a(x),", ",.b(y)", "x,.b(y)"])
def test_mixed_named_ordered_rejected(parser, mixed):
    with pytest.raises(ParseError):
        port_values(parser, "leaf inst(" + mixed + ");")
