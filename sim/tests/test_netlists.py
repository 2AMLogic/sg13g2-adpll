"""The committed DCO / detector netlists and testbenches match design/gen.py."""

import importlib.util
import shutil
import subprocess
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("gen", ROOT / "design" / "gen.py")
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)


class GeneratedFiles(unittest.TestCase):
    def test_committed_files_are_current(self):
        for rel, text in gen.files().items():
            with self.subTest(rel):
                self.assertEqual((ROOT / rel).read_text(), text)

    def test_only_stdcells(self):
        for cell, _, _ in [*gen.dco_cells(), *gen.bbpd_cells()]:
            self.assertTrue(cell.startswith("sg13g2_"), cell)

    def test_every_verilog_instance_is_protected(self):
        for rel in ("rtl/adpll_dco.v", "rtl/adpll_bbpd.v"):
            for line in (ROOT / rel).read_text().splitlines():
                if " sg13g2_" in line and not line.lstrip().startswith("//"):
                    self.assertIn('dont_touch = "true"', line)


@unittest.skipUnless(shutil.which("yosys"), "yosys not on PATH")
class SynthesisKeepsCells(unittest.TestCase):
    def _cells_after_synth(self, rel, top):
        cells = sorted({c for c, _, _ in [*gen.dco_cells(), *gen.bbpd_cells()]})
        stubs = "".join(
            "(* blackbox *) module %s(%s); %s endmodule\n" % (
                c, ", ".join(gen.PINS[c]),
                " ".join(f"{'output' if i == 0 else 'input'} {p};"
                         for i, p in enumerate(gen.PINS[c])))
            for c in cells)
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            stub = Path(tmp) / "stubs.v"
            stub.write_text(stubs)
            net = Path(tmp) / "net.json"
            subprocess.run(
                ["yosys", "-q", "-p",
                 f"read_verilog {stub} {ROOT / rel}; synth -flatten -top {top}; write_json {net}"],
                check=True, capture_output=True, text=True)
            import json
            module = json.loads(net.read_text())["modules"][top]
        return Counter(c["type"] for c in module["cells"].values()
                       if c["type"].startswith("sg13g2_"))

    def test_dco(self):
        self.assertEqual(self._cells_after_synth("rtl/adpll_dco.v", "adpll_dco"),
                         Counter(c for c, _, _ in gen.dco_cells()))

    def test_bbpd(self):
        self.assertEqual(self._cells_after_synth("rtl/adpll_bbpd.v", "adpll_bbpd"),
                         Counter(c for c, _, _ in gen.bbpd_cells()))


@unittest.skipUnless(shutil.which("iverilog"), "iverilog not on PATH")
class DetectorErrorSign(unittest.TestCase):
    """Logic only (ideal flop stub): the sign and size of pd_err."""

    def test_early_feedback_slows_the_oscillator(self):
        import tempfile
        bench = """
`timescale 1ns/1ps
module sg13g2_dfrbpq_1(output reg Q, input CLK, input D, input RESET_B);
    always @(posedge CLK or negedge RESET_B) Q <= RESET_B ? D : 1'b0;
endmodule
module tb;
    reg ref_clk = 0, fb_clk = 0, rst_n = 0;
    wire [8:0] pd_err;
    wire pd_valid;
    adpll_bbpd dut(ref_clk, fb_clk, rst_n, pd_err, pd_valid);
    task tick; begin #5 ref_clk = 1; #5 ref_clk = 0; end endtask
    initial begin
        #1 rst_n = 1;
        fb_clk = 1; tick; tick; $display("%0d %0d", $signed(pd_err), pd_valid);
        fb_clk = 0; tick; tick; $display("%0d %0d", $signed(pd_err), pd_valid);
    end
endmodule
"""
        with tempfile.TemporaryDirectory() as tmp:
            tb = Path(tmp) / "tb.v"
            tb.write_text(bench)
            out = Path(tmp) / "tb.vvp"
            subprocess.run(["iverilog", "-g2012", "-o", out, ROOT / "rtl/adpll_bbpd.v", tb],
                           check=True, capture_output=True)
            text = subprocess.run(["vvp", out], check=True, capture_output=True, text=True).stdout
        self.assertEqual(text.split(), ["-64", "1", "64", "1"])


if __name__ == "__main__":
    unittest.main()
