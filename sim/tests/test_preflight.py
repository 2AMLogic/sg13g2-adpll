"""Preflight negative cases against a fake PDK tree (no PDK or ngspice needed).

    cd sim && python3 -m unittest discover -s tests -t .
"""

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from harness import cli, runner
from harness.corners import build_grid, resolve_corners
from harness.pdk import find_pdk
from harness.testbench import load

SIM = Path(__file__).resolve().parent.parent
CONFIG = json.loads((SIM / "pdk.json").read_text())
CELLS = CONFIG["required_cells"]


def fake_pdk(root: Path, version: str | None = "0.3.0") -> Path:
    variant = root / "ihp-sg13g2"
    files = [CONFIG["model_lib"], *CONFIG["osdi"], *CONFIG["required_files"]]
    contents = {rel: "" for rel in files}
    for rel, marker in CONFIG["cell_views"].items():
        contents[rel] = "".join(marker.format(cell=c) + " x\n" for c in CELLS)
    for rel, text in contents.items():
        (variant / rel).parent.mkdir(parents=True, exist_ok=True)
        (variant / rel).write_text(text)
    if version is not None:
        (variant / ".fetched-version").write_text(version + "\n")
    return variant


class Preflight(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def selftest(self, variant: Path, ngspice: str = "ngspice-47") -> tuple[int, str]:
        err = io.StringIO()
        with mock.patch.dict(os.environ, {"SG13G2_PDK_PATH": str(variant)}), \
                mock.patch.object(cli, "ngspice_version", return_value=ngspice), \
                mock.patch.object(cli, "_grid", side_effect=AssertionError("simulated")), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            rc = cli.main(["selftest", str(SIM / "ring-delay"),
                           "--workdir", str(self.tmp / "work")])
        return rc, err.getvalue()

    def test_wrong_revision(self):
        rc, err = self.selftest(fake_pdk(self.tmp, "0.2.0"))
        self.assertEqual(rc, 3)
        self.assertIn("found 0.2.0", err)

    def test_unknown_revision(self):
        rc, err = self.selftest(fake_pdk(self.tmp, None))
        self.assertEqual(rc, 3)
        self.assertIn("records no version marker", err)

    def test_old_ngspice(self):
        rc, err = self.selftest(fake_pdk(self.tmp), "ngspice-42")
        self.assertEqual(rc, 3)
        self.assertIn("older than the validated engine", err)

    def test_missing_model_file(self):
        variant = fake_pdk(self.tmp)
        (variant / CONFIG["osdi"][0]).unlink()
        rc, err = self.selftest(variant)
        self.assertEqual(rc, 1)
        self.assertIn("missing required file", err)
        self.assertIn("psp103.osdi", err)

    def test_missing_cell_in_each_view(self):
        for index, (rel, marker) in enumerate(CONFIG["cell_views"].items()):
            with self.subTest(view=rel):
                variant = fake_pdk(self.tmp / str(index))
                # a longer name sharing the prefix must not satisfy the check
                path = variant / rel
                path.write_text(path.read_text().replace(
                    marker.format(cell=CELLS[0]), marker.format(cell=CELLS[0] + "6")))
                rc, err = self.selftest(variant)
                self.assertEqual(rc, 1)
                self.assertIn(f"{CELLS[0]} is not defined in {path}", err)


class PortableDeck(unittest.TestCase):
    def test_fleet_deck_names_no_local_path(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
                os.environ, {"SG13G2_PDK_PATH": str(fake_pdk(Path(tmp)))}):
            point = build_grid(resolve_corners(["tt"]), [27], [1.2])[0]
            deck = runner.compose_deck(
                load(SIM / "ring-delay"), find_pdk(SIM), point, portable=True)
            self.assertNotIn(tmp, deck)
            self.assertNotIn(str(SIM), deck)
            self.assertIn("pre_osdi $PDK_ROOT/ihp-sg13g2/", deck)
            self.assertIn('.include "ring.spice"', deck)


if __name__ == "__main__":
    unittest.main()
