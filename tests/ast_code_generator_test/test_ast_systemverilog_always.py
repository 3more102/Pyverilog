"""Round-trip already supported parser nodes without dropping SV process keywords."""
import pytest
from pyverilog.vparser.parser import VerilogParser
from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser import ast as vast

@pytest.mark.parametrize("statement,kind,keyword", [
    ("always_ff @(posedge clk) q <= a;", vast.AlwaysFF, "always_ff @(posedge clk)"),
    ("always_ff @(posedge clk or negedge rst) begin if (!rst) q <= 0; else q <= a; end", vast.AlwaysFF, "always_ff @(posedge clk or negedge rst)"),
    ("always_comb q = a;", vast.AlwaysComb, "always_comb "),
    ("always_comb begin q = a ^ b; end", vast.AlwaysComb, "always_comb "),
    ("always_latch if (en) q <= a;", vast.AlwaysLatch, "always_latch "),
    ("always_latch begin if (en) q <= a; end", vast.AlwaysLatch, "always_latch "),
    ("always @(posedge clk) q <= a;", vast.Always, "always @(posedge clk)"),
    ("always @* q = a;", vast.Always, "always @(*)"),
])
def test_process_roundtrip(tmp_path, statement, kind, keyword):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    source = "module m(input clk,rst,en,a,b, output reg q); "+statement+" endmodule"
    ast = parser.parse(source)
    before = ast.description.definitions[0].items[0]
    assert type(before) is kind
    generated=ASTCodeGenerator().visit(ast)
    assert keyword in generated
    after=parser.parse(generated).description.definitions[0].items[0]
    assert type(after) is kind
    assert ASTCodeGenerator().visit(after)==ASTCodeGenerator().visit(before)
