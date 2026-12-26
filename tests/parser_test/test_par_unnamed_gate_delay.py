import subprocess

import pytest
import pyverilog.vparser.ast as vast
from pyverilog.vparser.parser import VerilogParser, ParseError
from pyverilog.ast_code_generator.codegen import ASTCodeGenerator


SOURCE = """
module top(input a, input b, output slow_a, output slow_b,
           output named, output fast, output either);
  not #(20) (slow_a, a), (slow_b, b);
  not #(20) named_gate (named, a);
  not (fast, a);
  or #(3, 5) (either, a, b);
endmodule
"""

BENCH = """
`timescale 1ns/1ps
module bench;
reg a=0, b=0;
wire slow_a, slow_b, named, fast, either;
top dut(a,b,slow_a,slow_b,named,fast,either);
initial begin
  #25;
  if ({slow_a,slow_b,named,fast,either} !== 5'b11110) $fatal(1,"initial");
  a=1;
  #1;
  if ({slow_a,named,fast,either} !== 4'b1100) $fatal(1,"rise early");
  #3;
  if (either !== 1'b1 || slow_a !== 1'b1) $fatal(1,"or rise");
  #15;
  if (slow_a !== 1'b1 || named !== 1'b1) $fatal(1,"not before delay");
  #2;
  if ({slow_a,slow_b,named,fast,either} !== 5'b01001) $fatal(1,"not after delay");
  a=0;
  #4;
  if (either !== 1'b1 || fast !== 1'b1) $fatal(1,"or fall early");
  #2;
  if (either !== 1'b0 || slow_a !== 1'b0) $fatal(1,"or fall late");
  #15;
  if ({slow_a,slow_b,named,fast,either} !== 5'b11110) $fatal(1,"final");
  $display("PASS delayed primitive timing");
  $finish;
end
endmodule
"""


def instances(ast):
    return [item for item in ast.description.definitions[0].items
            if isinstance(item, vast.InstanceList)]


def test_unnamed_delayed_gate_ast(tmp_path):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    lists = instances(parser.parse(SOURCE))
    assert [item.module for item in lists] == ['not', 'not', 'not', 'or']
    assert [[item.name for item in group.instances] for group in lists] == [
        ['', ''], ['named_gate'], [''], ['']]
    assert [[arg.argname.value for arg in group.parameterlist]
            for group in lists] == [['20'], ['20'], [], ['3', '5']]


def test_unnamed_parameterized_module_stays_invalid(tmp_path):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    with pytest.raises(ParseError):
        parser.parse("module top; some_module #(1) (a,b); endmodule")


def test_delayed_gate_roundtrip_timing(tmp_path):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    generated = ASTCodeGenerator().visit(parser.parse(SOURCE))
    reparsed = instances(parser.parse(generated))
    assert [len(group.instances) for group in reparsed] == [2, 1, 1, 1]
    bench = tmp_path / 'bench.v'
    bench.write_text(BENCH)
    for name, content in [('original', SOURCE), ('generated', generated)]:
        dut = tmp_path / (name + '.v')
        dut.write_text(content)
        compiled = tmp_path / (name + '.vvp')
        subprocess.check_call(['iverilog', '-g2005', '-s', 'bench', '-o',
                               str(compiled), str(bench), str(dut)])
        result = subprocess.check_output(['vvp', str(compiled)], universal_newlines=True)
        assert 'PASS delayed primitive timing' in result
