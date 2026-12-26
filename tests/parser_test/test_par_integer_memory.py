import subprocess

import pyverilog.vparser.ast as vast
from pyverilog.vparser.parser import VerilogParser
from pyverilog.ast_code_generator.codegen import ASTCodeGenerator


SOURCE = """
module top;
  integer a[5:0], scalar, matrix[0:2][3:1];
  initial begin
    a[0] = -17;
    a[5] = 117;
    matrix[0][1] = -31;
    matrix[2][3] = 52;
    scalar = a[0] + a[5] + matrix[0][1] + matrix[2][3];
    $display("%0d %0d %0d %0d %0d", a[0], a[5],
             matrix[0][1], matrix[2][3], scalar);
  end
endmodule
"""


def integer_declarations(ast):
    return {decl.name: decl for item in ast.description.definitions[0].items
            if isinstance(item, vast.Decl)
            for decl in item.list if isinstance(decl, vast.Integer)}


def dimension_bounds(node):
    return [(dim.msb.value, dim.lsb.value)
            for dim in node.dimensions.lengths]


def test_parser_integer_memory(tmp_path):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    ast = parser.parse(SOURCE)
    integers = integer_declarations(ast)
    assert dimension_bounds(integers['a']) == [('5', '0')]
    assert dimension_bounds(integers['matrix']) == [('0', '2'), ('3', '1')]
    assert integers['scalar'].dimensions is None
    for decl in integers.values():
        assert decl.signed
        assert (decl.width.msb.value, decl.width.lsb.value) == ('31', '0')

    # Existing scalar declaration/initializer and signed form must still parse.
    control = integer_declarations(parser.parse(
        "module control; integer scalar = 7; integer signed other[2:0]; endmodule"))
    assert control['scalar'].dimensions is None
    assert control['scalar'].value.var.value == '7'
    assert dimension_bounds(control['other']) == [('2', '0')]


def test_integer_memory_codegen():
    dims = vast.Dimensions([vast.Length(vast.IntConst('3'), vast.IntConst('0')),
                            vast.Length(vast.IntConst('0'), vast.IntConst('1'))])
    node = vast.Integer('memory', signed=True, dimensions=dims)
    generated = ASTCodeGenerator().visit(node)
    assert ''.join(generated.split()) == 'integermemory[3:0][0:1];'


def test_integer_memory_round_trip(tmp_path):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    generated = ASTCodeGenerator().visit(parser.parse(SOURCE))
    reparsed = integer_declarations(parser.parse(generated))
    assert dimension_bounds(reparsed['a']) == [('5', '0')]
    assert dimension_bounds(reparsed['matrix']) == [('0', '2'), ('3', '1')]

    for name, source in [('original', SOURCE), ('generated', generated)]:
        verilog = tmp_path / (name + '.v')
        compiled = tmp_path / (name + '.vvp')
        verilog.write_text(source)
        subprocess.check_call(['iverilog', '-g2005', '-s', 'top',
                               '-o', str(compiled), str(verilog)])
        output = subprocess.check_output(['vvp', str(compiled)], text=True)
        assert output.strip() == '-17 117 -31 52 121'
