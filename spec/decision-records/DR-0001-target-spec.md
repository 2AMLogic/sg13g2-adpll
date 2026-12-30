# DR-0001: Target specification

Status: RATIFIED

- Spec: [`../target-spec.md`](../target-spec.md)
- Issue: #1
- Ratification takes effect when the PR lands after the required reviews.

## Context

Before this record, the README table was a draft. It asked for 200 MHz from a 10–50 MHz reference,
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
   MOS corners. The [harness](../../sim/harness/corners.py) maps them to the
   `mos_` sections in the [pinned PDK library](../../sim/pdk.json).
   Global corners do not exercise local device mismatch. R5–R7 also use
   that library's per-corner mismatch sections. The 200-draw minimum gives
   a `1 − 0.98^200 ≈ 98 %` chance of seeing at least one violation if 2 %
   of independent draws at a point violate the row. Passing the sampled
   instances establishes no production yield guarantee.
3. **Frequency tolerance.** ±0.1 % loop error plus the ±100 ppm reference. An
   integer-N loop has no intended mean offset; 0.1 % is five times tighter
   than the lock band and bounds a model's averaging error.
4. **Frequency acquisition and phase tracking.** Output edges give a
   frequency error independent of detector type. At N = 4, averaging across
   one reference period covers four output periods. Independent 50 ps period
   jitter gives that mean 25 ps
   RMS error, already 0.5 % of 5 ns. A 1 µs window averages roughly 200
   periods. The two-period margin at each end allows for boundary phase and
   jitter while requiring crossings to span roughly 980 ns or more. The
   window end is the first time the grader has observed the full interval.
   Reconfiguring between supported points keeps the target near 200 MHz, so
   the step tests also shift the entire DCO tuning curve by ±5 %. Keeping
   the shift active requires the loop to correct the frequency error.
   Extracted startup timing or a conservative bound makes reset acquisition
   include the time to produce a clock from the actual release state.
   For locked frequency and jitter measurements, pair the actual divider
   and reference edges without wrapping their time difference. A fixed
   phase offset is allowed. The one-output-period excursion bound catches
   accumulating error: a 0.05 % residual offset gains about five output
   cycles over a 10 000-period sample despite passing the R1 frequency band.
5. **DCO coverage ±10 %** (180–220 MHz). This is a chosen margin, not a
   derived one. It leaves the ±5 % step test reachable (180 × 1.05 = 189 MHz,
   220 × 0.95 = 209 MHz). C1 checks coverage under local mismatch, and C6
   addresses interconnect spread.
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
   delays say nothing about jitter. Include calibrated thermal and flicker
   noise in the periods used for R3. Quantifying an omitted component alone
   can understate the graded total jitter. The model is checked against a
   lower-level simulation (spec §5 step 6) and each case uses the largest
   per-seed value.
9. **Power** covers the whole block with a stated load. The 25 °C typical
   Liberty view does not establish digital internal power or leakage at
   27 °C. R4 grades the sum using digital characterization or an upper bound
   valid at the same 27 °C point as the extracted DCO and detector (C5).
   Topology and cells stay open for #3.
10. **Reference grading.** Exercise the input limits together to expose
    interactions among reference frequency, duty, slew and jitter. A
    documented conservative bound can cover cases with equivalent or
   bounded effects. R4 keeps the draft's 200 MHz condition. R7 and R8
   disable reference jitter to isolate quantization.
11. **STA clock constraints.** Grade all supported divider settings in the
    shipped views. Use the fastest supported reference and the shortest
    period the active digital logic can encounter on the DCO clock. Record
    the periods and generated clock relationships so that a timing pass
    demonstrates the intended clock rates.
12. **Physical power delivery.** R12 uses the existing three structural
    checks in [the implementation flow](../../flow/README.md). P&R confirms
    PDN generation, LVS compares signal and supply connections, and ERC
    verifies that the physical supply networks are continuous and tied.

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
| Lock time "from reset or frequency step" | Both, with extracted startup state and a persistent step (decision 4) | Defines it |
| Integer-N lock | Bound divider-to-reference phase excursion over the R1 and R3 sample (decision 4) | Defines locked operation |
| Power at 200 MHz, `tt`, 27 °C | Adds 1.20 V, 20 fF, whole block, N = 4/8/20 | Defines it |
| STA on the digital controller | Only the three shipped Liberty conditions | **Narrower** than the 45-point SPICE grid |
| Gate-level LVS with power connectivity | P&R, signal and power LVS, and ERC gates for R12 | Aligns signoff with the implementation flow |
| (none) | Frequency tolerance, reference stimulus, R5–R8 bounds | **New** requirements |

The jitter, lock-time, power and stretch numbers are unchanged from the draft.

## Evidence gaps

No limit below is known to be achievable. Each item names what settles it.

| ID | Gap | Settled by | Where |
|---|---|---|---|
| C1 | DCO coverage and coarse-band overlap under local mismatch | R5 deterministic and per-corner mismatch Monte Carlo code sweeps in spec §3 | #3, then post-layout |
| C2 | Raw fine-step size and monotonicity after routing and under local mismatch | R6 signed adjacent-code period differences from each C1 sweep, holding the device draw fixed | #3, then post-layout |
| C3 | Effect of detector offset, dead zone and resolution on acquisition and jitter | R7 extracted transfer sweep for each deterministic and mismatch realization in spec §3, propagated through the closed-loop model | #3 and loop modelling, then post-layout |
| C4 | Calibration of injected noise to DCO and detector device thermal and flicker noise in ngspice | A recorded method for both blocks, with the DCO method checked against an independent estimate for a small ring | Before any R3 grade |
| C5 | Whether the whole block meets 2.0 mW at 27 °C | Spec §6 sum of extracted DCO and detector power plus activity-annotated routed digital power characterized or conservatively bounded at 27 °C | #3, then post-layout |
| C6 | Effect of interconnect RC spread | Extraction sensitivity; a later record if it matters | Post-layout |
| C7 | STA between the three Liberty conditions and at `fs`/`sf` | Not covered by shipped views; stated as a limit of R13 | Open |
| C8 | Loop gains, bandwidth, word widths, and the closed-loop model itself | Loop modelling; #2 delivers the RTL it is checked against | Not yet tracked |
| C9 | DCO latency and phase at reset release over PVT | Extracted DCO startup or free-running traces with the actual reset and enable sequence, or conservative bounds carried into R2 | #3, then post-layout |

A missed target is recorded as a miss. It is not relaxed without a new record.

## Review and ratification

This record changes spec rows, so it needs an EE review and a market review by
distinct reviewers who authored neither it nor the PR, both against the current
head. Both reviews must approve before merge under the
[repository ratification procedure](../../CLAUDE.md). A new push restarts
the reviews.
