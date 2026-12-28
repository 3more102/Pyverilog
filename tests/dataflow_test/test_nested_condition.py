"""Regression for ternary expressions whose condition is itself a branch."""
from itertools import product

import pytest

from pyverilog.vparser.parser import VerilogParser
from pyverilog.dataflow.modulevisitor import ModuleVisitor
from pyverilog.dataflow.signalvisitor import SignalVisitor
from pyverilog.dataflow.bindvisitor import BindVisitor
from pyverilog.dataflow.dataflow import DFBranch, DFTerminal, DFEvalValue, DFIntConst
from pyverilog.dataflow.optimizer import VerilogDataflowOptimizer


@pytest.fixture(scope='module')
def parser(tmp_path_factory):
    return VerilogParser(outputdir=str(tmp_path_factory.mktemp('parser')), debug=False)


def analyze(parser, source, noreorder=False):
    # This is the real native parser + analyzer visitor pipeline, with no
    # external preprocessing required for these self-contained modules.
    module_visitor = ModuleVisitor()
    module_visitor.visit(parser.parse(source))
    module_info = module_visitor.get_moduleinfotable()
    signal_visitor = SignalVisitor(module_info, 'top')
    signal_visitor.start_visit()
    bind_visitor = BindVisitor(module_info, 'top', signal_visitor.getFrameTable(),
                               noreorder=noreorder)
    bind_visitor.start_visit()
    dataflow = bind_visitor.getDataflows()
    return dataflow.getTerms(), dataflow.getBinddict()


def expression(binddict, name):
    return next(binds[0].tree for term, binds in binddict.items() if str(term) == 'top.' + name)


def value(tree, env):
    # Independent evaluation for the binary-known input subset used below.
    if isinstance(tree, DFBranch):
        return value(tree.truenode if value(tree.condnode, env) else tree.falsenode, env)
    if isinstance(tree, DFTerminal):
        return env[str(tree.name).split('.')[-1]]
    if isinstance(tree, DFEvalValue):
        return tree.value
    if isinstance(tree, DFIntConst):
        return int(tree.value)
    raise AssertionError(type(tree))


@pytest.mark.parametrize('noreorder', [False, True])
@pytest.mark.parametrize('expr, oracle', [
    ('(a ? b : c) ? d : e', lambda a,b,c,d,e: d if (b if a else c) else e),
    ('(a ? (b ? c : d) : e) ? b : c', lambda a,b,c,d,e: b if ((c if b else d) if a else e) else c),
    ('a ? (b ? c : d) : e', lambda a,b,c,d,e: (c if b else d) if a else e),
])
def test_dynamic_condition(parser, noreorder, expr, oracle):
    source = 'module top(input a,b,c,d,e, output y); assign y=' + expr + '; endmodule'
    _, binddict = analyze(parser, source, noreorder=noreorder)
    tree = expression(binddict, 'y')
    for inputs in product((0, 1), repeat=5):
        assert value(tree, dict(zip('abcde', inputs))) == oracle(*inputs)


@pytest.mark.parametrize('kind', ['parameter', 'localparam'])
@pytest.mark.parametrize('expr, expected', [
    ('(1 ? 0 : 1) ? 7 : 3', 3),
    ('(0 ? 0 : 1) ? 7 : 3', 7),
    ('(1 ? (0 ? 0 : 2) : 0) ? 11 : 5', 11),
    ('1 ? 7 : 3', 7),
])
def test_constant_condition(parser, kind, expr, expected):
    source = 'module top(output [7:0] y); ' + kind + ' N=' + expr + '; assign y=N; endmodule'
    terms, binddict = analyze(parser, source)
    optimizer = VerilogDataflowOptimizer(terms, binddict)
    optimizer.resolveConstant()
    result = optimizer.optimize(expression(binddict, 'y'))
    assert isinstance(result, DFEvalValue)
    assert result.value == expected
