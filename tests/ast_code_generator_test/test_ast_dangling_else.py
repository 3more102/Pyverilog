import pytest

import pyverilog.vparser.ast as vast
from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser.parser import VerilogParser


def assign(value):
    return vast.BlockingSubstitution(vast.Lvalue(vast.Identifier("q")),
                                     vast.Rvalue(vast.IntConst(str(value))))


def inner_if():
    return vast.IfStatement(vast.Identifier("b"), assign(1), None)


@pytest.mark.parametrize("make_inner", [
    inner_if,
    lambda: vast.IfStatement(vast.Identifier("c"), assign(3), inner_if()),
    lambda: vast.WhileStatement(vast.Identifier("c"), inner_if()),
    lambda: vast.ForStatement(
        vast.BlockingSubstitution(vast.Lvalue(vast.Identifier("i")),
                                  vast.Rvalue(vast.IntConst("0"))),
        vast.LessThan(vast.Identifier("i"), vast.IntConst("1")),
        vast.BlockingSubstitution(vast.Lvalue(vast.Identifier("i")),
                                  vast.Rvalue(vast.Plus(vast.Identifier("i"), vast.IntConst("1")))),
        inner_if()),
    lambda: vast.WaitStatement(vast.Identifier("c"), inner_if()),
    lambda: vast.ForeverStatement(inner_if()),
])
def test_dangling_else(tmp_path, make_inner):
    stmt = vast.IfStatement(vast.Identifier("a"), make_inner(), assign(2))
    text = "module m(input a,b,c, output reg [1:0] q); integer i; initial " + ASTCodeGenerator().visit(stmt) + " endmodule"
    parsed = VerilogParser(outputdir=str(tmp_path), debug=False).parse(text)
    outer = parsed.description.definitions[0].items[-1].statement
    assert outer.false_statement == assign(2)


@pytest.mark.parametrize("body", [
    lambda: assign(1),
    lambda: vast.Block((inner_if(),)),
    lambda: vast.IfStatement(vast.Identifier("b"), assign(1), assign(3)),
])
def test_safe_true_branch_does_not_add_block(body):
    true_branch = body()
    codegen = ASTCodeGenerator()
    stmt = vast.IfStatement(vast.Identifier("a"), true_branch, assign(2))
    rendered = codegen.visit(stmt)
    assert rendered.startswith("if(a) " + codegen.visit(true_branch))
