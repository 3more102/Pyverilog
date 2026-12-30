import pytest
from pyverilog.vparser.ast import Block, Concat, Identifier, IntConst, Pointer


@pytest.mark.parametrize("cls", [Block, Concat])
@pytest.mark.parametrize("extra", [Identifier("b"), IntConst("1"), Pointer(Identifier("b"), IntConst("0"))])
def test_different_child_counts_are_unequal(cls, extra):
    a = cls((Identifier("a"),))
    b = cls((Identifier("a"), extra))
    assert a != b
    assert b != a


@pytest.mark.parametrize("cls", [Block, Concat])
def test_equal_structure_ignores_line_number(cls):
    a = cls((Identifier("a", lineno=1),))
    b = cls((Identifier("a", lineno=7),))
    assert a == b
    assert b == a
    assert hash(a) == hash(b)
    assert a != cls((Identifier("b"),))
    assert a != Identifier("a")
