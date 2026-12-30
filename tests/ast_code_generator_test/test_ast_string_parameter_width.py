import pytest

from pyverilog.ast_code_generator.codegen import ASTCodeGenerator
from pyverilog.vparser.parser import VerilogParser


@pytest.mark.parametrize("decl", [
    'parameter [7:0] NAME = "AB";',
    'parameter signed [7:0] NAME = "AB";',
    'localparam [31:0] NAME = "AB";',
    'localparam signed [31:0] NAME = "AB";',
    'parameter [15:0] NAME = "AB";',
    'parameter NAME = "AB";',
    'localparam NAME = "AB";',
    "parameter [7:0] NAME = 42;",
])
def test_string_parameter_width_roundtrip(tmp_path, decl):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    original = parser.parse("module top; " + decl + " endmodule")
    generated = ASTCodeGenerator().visit(original)
    reparsed = parser.parse(generated)
    original_decl = original.description.definitions[0].items[0].list[0]
    generated_decl = reparsed.description.definitions[0].items[0].list[0]
    assert type(generated_decl) is type(original_decl)
    assert generated_decl.signed == original_decl.signed
    assert generated_decl.value == original_decl.value
    assert generated_decl.width == original_decl.width
