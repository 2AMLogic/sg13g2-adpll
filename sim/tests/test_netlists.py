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


if __name__ == "__main__":
    unittest.main()
