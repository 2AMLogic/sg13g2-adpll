#!/usr/bin/env python3
"""Run the cocotb suites with Icarus; exit nonzero if any test fails.

    python3 -m venv .venv
    .venv/bin/pip install -r verification/requirements.txt
    .venv/bin/python verification/run_tests.py            # all suites
    .venv/bin/python verification/run_tests.py closed_loop
"""

import sys
from pathlib import Path

from cocotb.runner import get_results, get_runner

HERE = Path(__file__).resolve().parent
RTL = HERE.parent / "rtl"
BUILD = HERE.parent / "sim" / "build" / "verification"
BLOCKS = ("loop_filter", "divider", "lock_detect")

# name -> (RTL modules, toplevel, parameters)
SUITES = {name: ((name,), f"adpll_{name}", {}) for name in BLOCKS}
SUITES["closed_loop"] = ((*BLOCKS, "ctrl"), "adpll_ctrl",
                         {"KP_SHIFT": 0, "KI_SHIFT": 7})


def run(name):
    modules, top, parameters = SUITES[name]
    runner = get_runner("icarus")
    runner.build(sources=[RTL / f"adpll_{m}.v" for m in modules], hdl_toplevel=top,
                 parameters=parameters, build_dir=BUILD / name, always=True)
    xml = runner.test(hdl_toplevel=top, test_module=f"test_{name}", test_dir=HERE,
                      build_dir=BUILD / name, seed=1,
                      results_xml=BUILD / name / "results.xml")
    return get_results(xml)  # (tests, failures)


def main(names):
    failed = []
    for name in names or SUITES:
        tests, failures = run(name)
        print(f"suite {name}: {tests} tests, {failures} failed")
        if failures or not tests:
            failed.append(name)
    if failed:
        print(f"FAILED: {', '.join(failed)}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
