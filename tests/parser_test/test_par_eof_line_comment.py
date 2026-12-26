import subprocess

import pytest
import pyverilog.vparser.ast as vast
from pyverilog.vparser.parser import VerilogParser, VerilogCodeParser, ParseError
from pyverilog.ast_code_generator.codegen import ASTCodeGenerator


SOURCE = """module top;
  wire [7:0] q; // division must remain an operator on the next line
  assign q = 84 / 7;
  initial begin
    #1;
    $display("value=%0d // inside a string", q);
  end
endmodule"""


@pytest.mark.parametrize('suffix', ['', '\n', ' // end\n', ' // end', '//'])
def test_direct_parser_eof_comment(tmp_path, suffix):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    ast = parser.parse(SOURCE + suffix)
    top = ast.description.definitions[0]
    assert top.name == 'top'
    assert isinstance(top.items[1], vast.Assign)
    assert top.items[1].lineno == 3
    assert isinstance(top.items[1].right.var, vast.Divide)


def test_file_parser_eof_comment_roundtrip(tmp_path):
    source = tmp_path / 'top.v'
    source.write_text(SOURCE + ' // no final newline')
    parser = VerilogCodeParser([str(source)],
                               preprocess_output=str(tmp_path / 'pp.v'),
                               outputdir=str(tmp_path), debug=False)
    ast = parser.parse()
    generated = tmp_path / 'regenerated.v'
    generated.write_text(ASTCodeGenerator().visit(ast))
    for index, verilog in enumerate((source, generated)):
        compiled = tmp_path / ('test%d.vvp' % index)
        subprocess.check_call(['iverilog', '-g2005', '-s', 'top',
                               '-o', str(compiled), str(verilog)])
        result = subprocess.check_output(['vvp', str(compiled)], universal_newlines=True)
        assert result.strip() == 'value=12 // inside a string'


def test_no_comment_does_not_hide_invalid_tokens(tmp_path):
    parser = VerilogParser(outputdir=str(tmp_path), debug=False)
    with pytest.raises(ParseError):
        parser.parse('module top; endmodule /')
