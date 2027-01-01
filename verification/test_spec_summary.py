"""The README target table is machine-read, so its cells must stand alone.

A catalog imports the reference target from the table cell and the status from
the heading parenthetical, without reading the surrounding prose.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class SpecSummaryTests(unittest.TestCase):
    def setUp(self):
        self.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_reference_cell_states_the_support_rule(self):
        cells = re.findall(r"^\| Reference clock \(`f_ref`\) \| ([^|]*?) \|",
                           self.readme, re.MULTILINE)
        self.assertEqual(cells, ["200/N MHz, integer N = 4…20, ±100 ppm"])

    def test_power_row_states_the_graded_operating_points(self):
        cells = re.findall(r"^\| (Active power [^|]*?) \|", self.readme,
                           re.MULTILINE)
        self.assertEqual(cells, ["Active power (`200 MHz`, `tt`, 1.20 V, 27 °C, "
                                 "20 fF, N = 4, 8 and 20 only)"])

    def test_heading_status_matches_specification(self):
        spec = (ROOT / "spec" / "target-spec.md").read_text(encoding="utf-8")
        status = re.search(r"^Status: (\w+)", spec, re.MULTILINE).group(1)
        note = re.search(r"^## Target specification \((\w+)", self.readme,
                         re.MULTILINE)
        self.assertIsNotNone(note, "heading has no status note")
        self.assertEqual(note.group(1), status)


if __name__ == "__main__":
    unittest.main()
