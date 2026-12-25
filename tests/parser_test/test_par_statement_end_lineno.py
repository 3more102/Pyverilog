import pytest

from pyverilog.vparser.parser import VerilogParser


@pytest.fixture(scope='module')
def parser(tmp_path_factory):
    return VerilogParser(outputdir=str(tmp_path_factory.mktemp('parser')))


@pytest.mark.parametrize('statement, node_type', [
    ('for (i = 0; i < 2; i = i + 1)\n    q = i;', 'ForStatement'),
    ('while (q)\n    q = 0;', 'WhileStatement'),
    ('forever\n    #1;', 'ForeverStatement'),
    ('wait (q)\n    q = 0;', 'WaitStatement'),
    ('wait (q)\n    ;', 'WaitStatement'),
    ('@(posedge clk)\n    ;', 'EventStatement'),
    ('fork\n    q = 0;\njoin', 'ParallelBlock'),
    ('fork\njoin', 'ParallelBlock'),
    ('begin\n    q = 0;\nend', 'Block'),
])
@pytest.mark.parametrize('context', ['always', 'if', 'else'])
def test_statement_end_lineno(parser, statement, node_type, context):
    prefix = ('module m(input clk);\n'
              'integer i; reg q;\n'
              'always @(posedge clk)\n')
    if context == 'if':
        prefix += 'if (q)\n'
    elif context == 'else':
        prefix += 'if (q) q = 1;\nelse\n'
    source = prefix + statement + '\nendmodule\n'
    parser.lexer.reset_lineno()
    always = parser.parse(source).description.definitions[0].items[-1]
    body = always.statement
    if context == 'if':
        assert body.end_lineno == source.count('\n') - 1
        body = body.true_statement
    elif context == 'else':
        assert body.end_lineno == source.count('\n') - 1
        body = body.false_statement
    assert type(body).__name__ == node_type
    assert body.lineno == prefix.count('\n') + 1
    assert body.end_lineno == source.count('\n') - 1
    assert always.end_lineno == body.end_lineno


def test_nested_loop_end_lineno(parser):
    source = ('module m(input clk);\n'
              'integer i; reg q;\n'
              'always @(posedge clk)\n'
              'if (q)\n'
              '    for (i = 0; i < 2; i = i + 1)\n'
              '        while (q)\n'
              '            begin\n'
              '                q = 0;\n'
              '            end\n'
              'endmodule\n')
    parser.lexer.reset_lineno()
    always = parser.parse(source).description.definitions[0].items[-1]
    conditional = always.statement
    loop = conditional.true_statement
    while_loop = loop.statement
    assert [node.end_lineno for node in
            (always, conditional, loop, while_loop, while_loop.statement)] == [9] * 5
