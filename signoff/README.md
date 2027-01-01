# signoff

The block manifest that `klt signoff` grades against the eleven-item T1
("sim-validated") checklist, and the committed report of that grade. The fleet
roll-up (`klt signoff --fleet`) reads these two files instead of prose.

| File | What it is |
|---|---|
| [`block-manifest.json`](block-manifest.json) | The claim: block name, `kind`, what each partition denotes, and the evidence cited per T1 item. Edited by hand. |
| [`block-manifest.signoff.json`](block-manifest.signoff.json) | The verdict of record: the JSON report `klt signoff` wrote for that manifest. Generated; never edited by hand. |

These are the paths the fleet roll-up reads by convention, so do not rename
them.

Nothing here creates or changes a spec row or bound. The target spec is still
a draft (#1).

## Baseline (2027-01-01)

Tier **none** (`"tier": null`): **0 of 22** T1 rows met, every one
`unmet` / `no_evidence`. Graded by klt 0.10.15. The report is the record; this
paragraph is only a dated summary of it.

## Grade

Run from the repo root. The grader is the fleet's klayout-tools version,
`PIN_KLAYOUT_TOOLS_VERSION` in `2AMLogic/2am`'s
`infra/aws/batch-image-pins.env`. This repo declares no klayout-tools pin of
its own (2AMLogic/2am#7038), so read the version where it is defined:

```sh
fleet_klt="$(gh api repos/2AMLogic/2am/contents/infra/aws/batch-image-pins.env \
  -H 'Accept: application/vnd.github.raw' \
  | sed -n 's/^PIN_KLAYOUT_TOOLS_VERSION="\(.*\)"$/\1/p')"

uvx --from "klayout-tools==$fleet_klt" klt signoff \
  --manifest signoff/block-manifest.json \
  -o signoff/block-manifest.signoff.json
```

| Exit | Meaning |
|---|---|
| 0 | Tier T1: every T1 row met. |
| 3 | Graded, but at least one T1 row is unmet. **Expected today.** The report is still written and is valid JSON. |
| 1 | The manifest is malformed. Nothing is written. |

**Read the report only if grading exits 0 or 3.** Then use its `tier` field to
gate signoff. On any other exit, stop. For example, an invalid `kind` leaves
the previous report in place. `-o` rewrites the file only when its bytes change.

The report names the build that produced it:
`jq .build signoff/block-manifest.signoff.json`.

[`../layout/toolchain.json`](../layout/toolchain.json) pins klt for the layout
flow. It is a separate pin and plays no part in grading.

## Check the committed report

```sh
uvx --from "klayout-tools==$fleet_klt" klt signoff \
  --manifest signoff/block-manifest.json \
  --check signoff/block-manifest.signoff.json
```

`status: match` and exit 0 mean the committed report still reproduces. Exit 3
(`status: drifted`) names each field that moved: regenerate the report with the
command above and commit it with the change that caused the drift.

`--check` leaves the `build` block and the checklist's wording out of the
comparison, so a newer fleet version still reports `match` unless a verdict
changes. Regenerate whenever the manifest or any cited evidence changes.

## Why `kind` is `mixed-signal`

Every cell in this block is a `sg13g2_stdcell` cell, but the block needs two
different verification methods, and the T1 checklist has one column for each:

| | Analog partition | Digital partition |
|---|---|---|
| Contents | DCO and the detector's two flops | controller and the detector's `pd_err`/`pd_valid` encoding |
| Behaviour depends on | cell and wire delay: oscillation frequency, tuning step, sampling boundary | logic function and clocked timing |
| Method the checklist asks for | SPICE across PVT, repeated on the extracted netlist | functional test suite and multi-corner STA on the synthesized, routed netlist |
| Sources | `design/gen.py` and the netlists it generates | `rtl/adpll_ctrl.v`, the three modules it instantiates, and the encoding in `rtl/adpll_bbpd.v` |

A single-kind manifest has one row per item, so it can take only one of the
two methods:

- `digital` would grade item 5 on static timing and a functional suite, or on
  SPICE under the checklist's full-custom sub-case, but not both. Timing
  closure cannot show a frequency range, a fine step or a jitter figure, and
  SPICE of the oscillator says nothing about the controller.
- `analog` has no row for the controller's synthesis and timing.

This matches the draft physical-signoff row in the [README](../README.md): STA
on the controller, extracted SPICE on the oscillator and detector.

The split is by verification method, not by layout region. No layout exists, so
whether the two partitions end up in one routed stream is undecided.

## Partition boundary: provisional

`partition_boundary` in the manifest names the cells, nets and crossings on
each side as the sources stand today. `klt signoff` reports it on every row and
never grades it. It is marked **PROVISIONAL** because:

- the target spec is not ratified (#1);
- the detector choice is a proposed decision record
  ([DR-0002](../spec/decision-records/DR-0002-dco-and-phase-detector.md)): it
  is a bang-bang detector, not a TDC, and only a TDC tap delay was simulated;
- no top-level module, code-to-bank decoder or frequency-acquisition logic
  exists, so `en`, `coarse_t`, `fine_e` and `code` are crossings with one end
  missing.

Update both statements and regenerate the report whenever the generator or the
RTL hierarchy changes. Keep the PROVISIONAL marker until #1 is ratified.

## Evidence: empty on purpose

A row is `met` only when the manifest cites a passing `klt` JSON envelope whose
provenance matches the current sources. This repo has none yet:

- `sim/*/records/` and `sim/dco-pd-results.md` are this repo's own harness
  records. They are pre-layout characterization against draft limits, not
  `klt sim` envelopes graded against a ratified spec.
- The cocotb suites in `verification/` are not `klt functional-verification`
  reports, and the closed-loop suite uses a behavioural oscillator and
  detector.
- There is no synthesized netlist, layout, DRC, LVS or extraction.
- Items 1, 9 and 10 need an attestation envelope from
  `klt signoff --attest <item> --inventory <file>`. No inventory exists.

When evidence lands:

1. Cite it under its item id: bare (`"3"`) for both partitions, or
   `"5.analog"` / `"5.digital"` for one.
2. Cite only an envelope that exists, passes and is fresh. Never stub an entry
   to turn a row green.
3. Regenerate the report and commit it in the same change.
