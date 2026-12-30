# sg13g2-adpll

A synthesizable all-digital PLL on the [IHP SG13G2](https://github.com/IHP-GmbH/IHP-Open-PDK) open PDK,
designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools) and the open-source
flow — cocotb + Icarus and Yosys/OpenROAD on the digital side, xschem + ngspice
on the analog side.

It locks a standard-cell digitally controlled oscillator (DCO) to a reference clock of 200/N MHz (integer N = 4…20, ±100 ppm) using a standard-cell phase/time-to-digital detector and programmable PI digital loop filter on `sg13g2_stdcell`, requiring no custom analog charge pump or LC tank. It is the IHP SG13G2 port of [`sky130-adpll`](https://github.com/2AMLogic/sky130-adpll).

## Status

```
Area (measured, post-layout): not yet measured
Design stage: spec
```

<!-- The two fields above are correct as they stand for a repo where nothing is
     built yet, so there is nothing to fill in here — only to keep current. They
     are a fixed-location summary a chip-level integrator reads without parsing
     the prose below, so the keys, their spelling, and their order do not change.

     Area (measured, post-layout): the as-built area of a DRC-clean,
     LVS-matched layout, as a number with units (e.g. 1.059 mm²), taken from
     this repo's own committed measurement. Never a target, a plan, or an
     estimate — the ratified bound is the AREA row of the target-specification
     table below. Until a layout exists, the literal "not yet measured".

     Design stage: exactly one token, from this ladder, in order —
     spec | schematic-sim | layout-DRC-LVS-clean | extracted-verified | silicon
     — describing what this repo has produced and recorded evidence for, never
     what it is aiming at. One token; not a range, not a hedge, not prose. -->

**Just opened, specification phase.** Nothing is designed yet, nothing has been
taped out, and nothing has been measured.

**What does not exist yet:** no `sg13g2_stdcell` DCO delay-stage netlist, no TDC/bang-bang phase-detector selection record, no SPICE characterization of DCO step resolution, and no routed layout. The only simulations so far are harness bring-up (`sim/ring-delay/`) and behavioral RTL tests (`verification/`); neither is a performance result.

**Not being built yet, and what it waits on:**

- **DCO step size and phase-detector topology on `sg13g2_stdcell`.** Standard-cell gate delays on 130 nm 1.2 V SG13G2 are markedly faster than on SKY130 `hd` cells, shifting both DCO center range and TDC resolution (issue #1 and issue #3).
- **Post-layout SPICE jitter measurement.** Digital RTL simulation with ideal delays cannot measure quantization or thermal jitter; timing-critical DCO and TDC cells must be characterized in ngspice across the 45-corner SG13G2 PVT grid.

## Built agent-native

Every specification, decision record, testbench, and line of documentation in
this repo is produced by AI agents working from a ratified spec and an
append-only evidence trail — not human-authored work that agents merely
assisted with. Verification is the product: every claim traces to a recorded
result. Where the agents hit friction with the open-source tooling — most often
[klayout-tools](https://github.com/2AMLogic/klayout-tools) — that friction gets
filed as a public issue against the tool itself, so the fix benefits everyone
using IHP SG13G2, not just this repo.

## Target specification (RATIFIED, see [DR-0001](spec/decision-records/DR-0001-target-spec.md))

The governing limits, operating points and measurement methods are in
[`spec/target-spec.md`](spec/target-spec.md)
([DR-0001](spec/decision-records/DR-0001-target-spec.md)). The table below
summarizes it; where the two differ, the specification governs. These are design
targets: none has been measured. Stretch values are not graded for acceptance.

| Parameter | Target | Stretch |
|---|---|---|
| Output clock frequency (`f_out`) | 200 MHz nominal (integer-N lock across PVT on `sg13g2_stdcell`) | 400 MHz or fractional-N |
| Reference clock (`f_ref`) | 200/N MHz, integer N = 4…20, ±100 ppm | — |
| Core supply (`VDD`) | 1.2 V ± 10 % (`1.08–1.32 V`), −40 °C to 125 °C (`sg13g2_stdcell`) | — |
| RMS period jitter (post-layout SPICE + closed-loop noise model) | ≤ 1.0 % of output period (`≤ 50 ps` RMS at 200 MHz) across PVT | ≤ 0.5 % (`≤ 25 ps`) |
| Lock time (from reset or frequency step to ± 0.5 % frequency error) | ≤ 20 µs | ≤ 5 µs |
| Active power (`200 MHz`, `tt`, 1.20 V, 27 °C, 20 fF, N = 4, 8 and 20 only) | ≤ 2.0 mW | ≤ 1.0 mW |
| Implementation constraint | Standard cells (`sg13g2_stdcell`) only — no custom analog devices or `cap_cmim` loop filter | — |
| Physical signoff | DRC clean, gate-level LVS match with power connectivity, STA on digital controller + extracted SPICE on DCO/TDC | — |

Issue #1 takes this target spec through review. A separate EE reviewer and a
separate market reviewer, neither the author of the PR or of the design, read
centrally pinned instructions and record their reviews against the PR's current
head; once every review that applies approves that head, the PR merges without
prior operator sign-off (the operator holds a 24-hour post-merge veto, and
nothing posts `2am/ratification` here). The review instructions are not stored
in this repo, and a new push to the PR starts the reviews over.

## Repo layout

```
design/        schematics (xschem)
flow/          synthesis + place-and-route (Yosys, OpenROAD)
layout/        physical verification (DRC/LVS) + its tooling; artifact locations set by the adopted flow
measurements/  silicon characterization (empty until tape-out)
rtl/           Verilog sources
sim/           analog testbenches + PVT corner results
spec/          ratified spec + decision records
verification/  cocotb testbenches
```

## License

Apache License 2.0 — see [LICENSE](LICENSE).
