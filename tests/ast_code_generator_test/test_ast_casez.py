"""Regression for #137: code generation must preserve casez semantics."""
import shutil
import subprocess

import pytest

from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser.ast import CasezStatement
from pyverilog.vparser.parser import VerilogParser


SOURCE = """
module decoder(input [1:0] sel, output reg [1:0] result);
  always @* begin
    casez (sel)
      2'b1?: result = 2'd1;
      2'b?1: result = 2'd2;
      2'b00: result = 2'd3;
      default: result = 2'd0;
    endcase
  end
endmodule
"""


def casez_nodes(node):
    if isinstance(node, CasezStatement):
        yield node
    for child in node.children():
        yield from casez_nodes(child)


def generated_decoder(tmp_path):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    tree = parser.parse(SOURCE)
    code = ASTCodeGenerator().visit(tree)
    return parser, code


def test_casez_round_trip(tmp_path):
    parser, code = generated_decoder(tmp_path)
    assert 'casez(' in code
    nodes = list(casez_nodes(parser.parse(code)))
    assert len(nodes) == 1
    assert len(nodes[0].caselist) == 4
    assert nodes[0].caselist[-1].cond is None
    assert nodes[0].caselist[0].cond[0].value == "2'b1?"
    assert nodes[0].caselist[1].cond[0].value == "2'b?1"


def test_casez_four_state_simulation(tmp_path):
    if not shutil.which("iverilog") or not shutil.which("vvp"):
        pytest.skip("Icarus Verilog required for RTL semantics check")

    _, generated = generated_decoder(tmp_path)
    # Four-state truth table, first match wins. Z (and ?) are wildcards in
    # casez, but X is not. In particular x0/0x must reach default.
    expected = {
        "00": 3, "01": 2, "0x": 0, "0z": 2,
        "10": 1, "11": 1, "1x": 1, "1z": 1,
        "x0": 0, "x1": 2, "xx": 0, "xz": 2,
        "z0": 1, "z1": 1, "zx": 1, "zz": 1,
    }
    tb = """module tb;
  reg [1:0] sel;
  wire [1:0] result;
  decoder dut(sel, result);
  initial begin
"""
    for pattern, result in expected.items():
        tb += (
            "    sel = 2'b{}; #1; "
            "if (result !== 2'd{}) $fatal(1, \"casez input {}\");\n"
        ).format(pattern, result, pattern)
    tb += '    $display("PASS: 16 four-state casez combinations");\n    $finish;\n  end\nendmodule\n'
    rtl = tmp_path / "decoder.v"
    bench = tmp_path / "bench.v"
    executable = tmp_path / "decoder.vvp"
    rtl.write_text(generated)
    bench.write_text(tb)
    subprocess.run(
        ["iverilog", "-g2012", "-s", "tb", "-o", str(executable), str(rtl), str(bench)],
        check=True, capture_output=True, text=True,
    )
    result = subprocess.run(
        ["vvp", str(executable)], check=True, capture_output=True, text=True,
    )
    assert "PASS: 16 four-state casez combinations" in result.stdout
