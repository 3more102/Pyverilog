import pytest

from pyverilog.dataflow.dataflow import DFEvalValue, DFOperator
from pyverilog.dataflow.optimizer import VerilogOptimizer


@pytest.mark.parametrize("a,b,quotient,remainder", [
    (7, 3, 2, 1),
    (-7, 3, -2, -1),
    (7, -3, -2, 1),
    (-7, -3, 2, -1),
    (-1, 3, 0, -1),
    (1, -3, 0, 1),
    (2**100 + 1, 1, 2**100 + 1, 0),
    (2**100 + 1, 2**99, 2, 1),
    (-(2**100 + 1), 2**99, -2, -1),
])
def test_integer_division_and_remainder(a, b, quotient, remainder):
    optimizer = VerilogOptimizer({})
    args = (DFEvalValue(a, 128), DFEvalValue(b, 128))
    assert optimizer.optimizeConstant(DFOperator(args, "Divide")).value == quotient
    assert optimizer.optimizeConstant(DFOperator(args, "Mod")).value == remainder


def test_real_division_unchanged():
    optimizer = VerilogOptimizer({})
    args = (DFEvalValue(7.0, 32, isfloat=True), DFEvalValue(2, 32))
    assert optimizer.optimizeConstant(DFOperator(args, "Divide")).value == 3.5
