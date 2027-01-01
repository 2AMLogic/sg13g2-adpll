# DR-0003: files ported from sky130-adpll, and how each differs

Status: proposed

- Issue: #10. Process record: changes no spec row or bound, and no RTL or test
  behavior. It describes files that were already in the tree.
- Source: [`2AMLogic/sky130-adpll`](https://github.com/2AMLogic/sky130-adpll)
  at commit `c3a74244b80b2d77a108ad1b525f06c2373870ea`.
- Pin and stamps: [`reuse.lock.json`](../../reuse.lock.json). Each `sha256`
  there is of the **upstream** file at that commit, not of the local file.
- Every ported file differs from its source, so every entry names this record
  as its `diverged` reason. No file is a byte-identical copy, so there is no
  `common/` directory.

## How to check

```sh
python3 scripts/reuse-check.py .                      # lock, local files, this record
python3 scripts/reuse-check.py . --siblings-root DIR  # also each stamp, against DIR/sky130-adpll
git -C DIR/sky130-adpll show c3a74244b80b2d77a108ad1b525f06c2373870ea:UPSTREAM | diff - LOCAL
```

Without `--siblings-root` the checker looks for the sibling beside this repo.
If it finds no checkout holding the pinned commit it cannot check a stamp, and
prints `UNVERIFIED`. CI (job `reuse` in
[`tests.yml`](../../.github/workflows/tests.yml)) fetches the sibling at the
pinned commit, runs both commands, and fails if any import is left unverified.
[`scripts/reuse-check.py`](../../scripts/reuse-check.py) is an unedited copy of
the shared per-repo checker.

## What differs

| Upstream file | Local file | Difference |
|---|---|---|
| `rtl/adpll_loop_filter.v` | same path | comments only (decision 1) |
| `rtl/adpll_divider.v` | same path | comments only (decision 1) |
| `rtl/adpll_lock_detect.v` | same path | comments only (decision 1) |
| `verification/test_loop_filter.py` | same path | negative control; one added test (decision 2) |
| `verification/test_divider.py` | same path | negative control (decision 2) |
| `verification/test_lock_detect.py` | same path | negative control (decision 2) |
| `verification/_common.py` | same path | one helper removed (decision 2) |
| `rtl/adpll_top.v` | `rtl/adpll_ctrl.v` | renamed; DCO code splitter removed (decision 3) |

## Decision 1: the three RTL blocks keep their local comments

The logic is the upstream logic. With `//` comments and blank lines removed,
each local file equals its upstream file (checked with `sed 's://.*$::'` on
both sides and `diff -wB`).

The comments differ in three ways:

- A two-line header names the source repository, commit and path.
- References to the sibling's spec rows (5, 8, 8a, 9), its open item O4, its
  "Fallback" divider setting and its issue 69 are removed. Those numbers belong
  to the sibling's spec and tracker. This repo's spec is still in review (#1),
  so here they would point at nothing or at the wrong thing.
- Three notes are added. The loop filter's `code` uses the integrator value
  from before the current sample. The divider is for `n >= 2`. The lock
  detector deasserts when `|err| > UNLOCK_THRESH`.

*Rejected:* restoring the upstream bytes under `rtl/common/`. The local files
would then match their stamps, which the checker can confirm without the
sibling. But it would bring back comments that cite another repo's spec rows,
and CI already checks each stamp against the sibling. Revisit when this repo's
spec is settled or when one of these files changes upstream.

## Decision 2: the test suites use cocotb's expected-failure flag

Each suite ends with a negative control: a deliberately wrong assertion that
must fail.

- **Upstream** runs the control in a second simulator invocation. The test
  catches its own `AssertionError`, calls `control_failed()` to write a marker
  file, and re-raises. Its runner needs the marker to tell an assertion failure
  from a crash.
- **Here** the control is marked `@cocotb.test(expect_fail=True)` and runs
  with the other tests. cocotb 1.9.2 counts it as passed only if it ends in an
  assertion failure. `control_failed()` and its `import os` are removed from
  `_common.py` because nothing calls them; the rest of that file is unchanged.

The distinction upstream's marker makes is kept. Two local probes of the
divider suite (not recorded evidence) both made `run_tests.py` exit 1: one with
the control's assertion made true, one with the assertion replaced by
`raise RuntimeError`.

Why: the sibling's runner and its `check_records.py` write and grade JSON
result records and support gate-level runs. This repo has neither yet, so
[`verification/run_tests.py`](../../verification/run_tests.py) is a new,
much smaller runner, and the marker had no reader.

Other differences in the three suites:

- A two-line header names the source.
- `test_loop_filter.py` adds `test_proportional_and_accumulated_response`, a
  hand-computed check of the proportional step and of the integral term.
- Comments that cited the sibling's spec rows 5 and 9 are reworded, for the
  reason given in decision 1.

## Decision 3: `adpll_ctrl.v` is recorded as a changed copy of `adpll_top.v`

`rtl/adpll_ctrl.v` was written by editing the sibling's `rtl/adpll_top.v`, so
it is an import with a recorded divergence. It is not an `in_tree` entry: that
list is for a block that a sibling on the **same** PDK builds.

Differences:

- The module is named `adpll_ctrl`.
- The `adpll_dco_code` instance is removed, with its outputs `dco_coarse[5:0]`
  and `dco_fine[5:0]`.
- The loop filter's word, an internal 14-bit wire upstream, is the output
  `code`. Its width is the new parameter `CODE_W`, passed to the loop filter.
  The default is 14, the upstream width.
- Comments are rewritten.

The divider, loop filter and lock detector are instantiated and connected as
they are upstream.

Why the interface stops at `code`:

- The sibling's `adpll_dco_code` fixes the word as 6 coarse bits, 6 fine bits
  and 2 dither bits. That is the code format of the sibling's oscillator.
- When the controller was ported, this repo's DCO bank was not designed (#3),
  so there was no format to split the word into.
- [DR-0002](DR-0002-dco-and-phase-detector.md) has since chosen a different
  one: 64 coarse positions, a 5-bit fine code and 3 dither bits
  (`k = 63 - code[13:8]`, `f = code[7:3]`, `code[2:0]`).
- That decoder is not written yet. DR-0002 found every simulated coarse carry
  non-monotonic, so it must freeze `k` after acquisition or skip the
  overlapped codes. The sibling's fixed split does neither.

So the controller hands over the whole word, and the decoding stays with the
DCO.

## Not imported

- The rest of the sibling's `rtl/` and `verification/` is not taken. That
  includes `rtl/adpll_dco_code.v`, `verification/run_tests.py`,
  `verification/check_records.py`, `verification/test_dco_code.py`,
  `verification/test_top.py` and the gate-level flow.
- Written here: `verification/run_tests.py` and
  `verification/test_closed_loop.py`. `rtl/adpll_dco.v` and `rtl/adpll_bbpd.v`
  are generated (DR-0002).
- `verification/requirements.txt` holds the same single pin as the sibling's
  file, `cocotb==1.9.2`, and none of its other text.

## When upstream changes

The checker prints a stale-pin note when a stamped file has changed upstream
since the pinned commit. That is information, not a failure. Taking such a
change means a new commit and new stamps in `reuse.lock.json`, and a later
record that says what was taken and how the differences above were carried
over.
