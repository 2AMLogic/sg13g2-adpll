# DR-0001: Target specification

Status: proposed

- Spec: [`../target-spec.md`](../target-spec.md)
- Issue: #1
- Ratified by the operator's approval of the PR that lands it; merging that PR
  is the ratification act.

## Context

The README table is a draft. It asks for 200 MHz from a 10–50 MHz reference,
which direct integer-N feedback can give exactly only at `200/N MHz`, and it
gives no measurement definitions. #2 and #3 need limits they can grade.

## Decisions and rationale

1. **Discrete operating points.** 17 pairs, N = 4–20, each reference held to
   ±100 ppm. Other references are unsupported.
   *Rejected:* any reference in 10–50 MHz with `N = round(200/f_ref)`: the
   output would then miss 200 MHz by up to about 11 % (45 MHz: N = 4 gives
   180 MHz, N = 5 gives 225 MHz), which is not "200 MHz nominal".
   *Rejected:* fractional-N in the baseline: it is the draft's stretch goal.
2. **45-point grid**, from the draft supply and temperature range and the five
   MOS corners in `sim/harness/corners.py`. The PDK's sections carry a `mos_`
   prefix; mapping them in the harness is #2's work.
3. **Frequency tolerance.** ±0.1 % loop error plus the ±100 ppm reference. An
   integer-N loop has no intended mean offset; 0.1 % is five times tighter
   than the lock band and bounds a model's averaging error.
4. **Lock definition.** Frequency error from output edges, so that it does not
   depend on the detector type. The window is 1 µs because one reference
   period is too short: at N = 4, independent 50 ps period jitter gives the
   mean of four periods 25 ps RMS, which is already 0.5 % of 5 ns. "Frequency
   step" is read as both a reconfiguration between supported points and a ±5 %
   DCO disturbance, because with a fixed 200 MHz output a reconfiguration
   alone does not move the target.
5. **DCO coverage ±10 %** (180–220 MHz). This is a chosen margin, not a
   derived one. It leaves the ±5 % step test reachable (180 × 1.05 = 189 MHz,
   220 × 0.95 = 209 MHz) and leaves room for effects the grid omits (local
   mismatch, interconnect spread). C1 tests whether it is enough.
6. **DCO fine step ≤ 20 ps.** A code toggling between two neighbours at equal
   duty gives a period standard deviation of half the step. Allocating 10 ps
   RMS to the DCO quantization gives 20 ps = 0.4 % of 5 ns, which is also
   inside the ±0.5 % lock band.
7. **Quantization budget.** 10 ps RMS each for detector and DCO. If
   independent they combine to 14.1 ps, leaving
   `sqrt(50² − 14.1²) = 48.0 ps` for device noise and reference-driven
   jitter. The budget does not choose between a TDC and a bang-bang detector.
   *Sizing guidance only, not a limit:* for a linear loop correcting at most
   the whole measured time error over N ≥ 4 output periods, a TDC step Δt
   contributes about `Δt / (sqrt(12) × 4)` per period, so Δt ≤ 138 ps would
   meet 10 ps. Limit cycles and loop dynamics can make this optimistic; C3
   establishes the real bound.
8. **Jitter is graded by model over extracted data.** ngspice transient noise
   on the whole closed loop across 45 × 17 conditions is not practical, and RTL
   delays say nothing about jitter. The model is checked against a lower-level
   simulation (spec §5 step 6). The largest per-seed value is used so that
   averaging cannot hide a bad run.
9. **Power** covers the whole block with a stated load. Topology and cells stay
   open for #3.

## Assumptions

- Reference: 45–55 % duty, ≤ 100 ps edges, ≤ 5 ps RMS white edge jitter,
  ±100 ppm.
- Output load 20 fF, ideal supply.
- −40 to 125 °C is the simulator temperature of the devices (no self-heating).
- One extraction (nominal interconnect) stands for interconnect spread (C6).

## Proposed departures from the README draft

| Draft | Proposed | Effect |
|---|---|---|
| Reference 10–50 MHz | 17 discrete references within that range | **Narrows** the claim |
| Jitter "across PVT" | 45-point grid, ideal supply, post-layout basis | Defines it; supply-noise jitter is **not** covered |
| Lock time "from reset or frequency step" | Both, with step defined (decision 4) | Defines it |
| Power at 200 MHz, `tt`, 27 °C | Adds 1.20 V, 20 fF, whole block, N = 4/8/20 | Defines it |
| STA on the digital controller | Only the three shipped Liberty conditions | **Narrower** than the 45-point SPICE grid |
| (none) | Frequency tolerance, reference stimulus, R5–R8 bounds | **New** requirements |

The jitter, lock-time, power and stretch numbers are unchanged from the draft.

## Evidence gaps

No limit below is known to be achievable. Each item names what settles it.

| ID | Gap | Settled by | Where |
|---|---|---|---|
| C1 | Whether a standard-cell DCO covers 180–220 MHz at all 45 points, and whether 10 % covers mismatch | DCO SPICE over the grid; mismatch Monte Carlo (`mos_*_mismatch`) | #3, then post-layout |
| C2 | Achievable fine step and monotonicity, especially after routing | DCO SPICE, pre- and post-layout | #3, then post-layout |
| C3 | Detector timing resolution needed for R7 with a real loop | Detector SPICE plus the closed-loop model | #3 and loop modelling |
| C4 | Calibration of injected noise to device thermal and flicker noise in ngspice | A recorded method, checked against an independent estimate for a small ring | Before any R3 grade |
| C5 | Whether 2.0 mW is achievable | Power of DCO and detector, then the routed block | #3, then post-layout |
| C6 | Effect of interconnect RC spread | Extraction sensitivity; a later record if it matters | Post-layout |
| C7 | STA between the three Liberty conditions and at `fs`/`sf` | Not covered by shipped views; stated as a limit of R13 | Open |
| C8 | Loop gains, bandwidth, word widths, and the closed-loop model itself | Loop modelling; #2 delivers the RTL it is checked against | Not yet tracked |

A missed target is recorded as a miss. It is not relaxed without a new record.

## Review and ratification

This record changes spec rows, so it needs an EE review and a market review by
distinct reviewers who authored neither it nor the PR, both against the current
head, then operator ratification with `2am/ratification` green on that head. A
new push restarts the reviews.
