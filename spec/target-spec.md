# sg13g2-adpll target specification

Status: RATIFIED

Ratified by the operator's approval of the PR that lands it; merging that PR
is the ratification act. Rationale and evidence gaps:
[DR-0001](decision-records/DR-0001-target-spec.md).

Every number here is a design target. **Nothing has been simulated or
measured.** Changing a row or bound needs a new decision record.

## 1. Operating points

`f_out = N × f_ref` (direct integer-N feedback). The baseline output is
200 MHz. The supported operating points are exactly these 17 pairs:
integer `N` from 4 to 20, with `f_ref = 200 MHz / N`.

| N | f_ref (MHz) | N | f_ref (MHz) | N | f_ref (MHz) |
|---|---|---|---|---|---|
| 4 | 50.000000 | 10 | 20.000000 | 16 | 12.500000 |
| 5 | 40.000000 | 11 | 18.181818 | 17 | 11.764706 |
| 6 | 33.333333 | 12 | 16.666667 | 18 | 11.111111 |
| 7 | 28.571429 | 13 | 15.384615 | 19 | 10.526316 |
| 8 | 25.000000 | 14 | 14.285714 | 20 | 10.000000 |
| 9 | 22.222222 | 15 | 13.333333 | | |

**Support rule.** A reference `f` with divider `N` is supported if and only if
`N` is an integer in 4–20 and `|f × N / 200 MHz − 1| ≤ 100 ppm`. The expected
output is `N × f`.

**References between these points are unsupported.** A reference inside
10–50 MHz that fails the rule (for example 30 MHz) has no guarantee of lock,
output frequency, jitter, lock time or power, whatever `N` is programmed. The
block is not required to detect or reject it. `N` outside 4–20 is likewise
unsupported.

**Reference stimulus.** The supported waveform has mean frequency within the
support rule, duty cycle 45–55 %, 10–90 % rise and fall ≤ 100 ps, and white
edge jitter ≤ 5 ps RMS. Frequency, duty and slew describe the waveform
before jitter is applied.

**Reference grading (R10).** For R1–R3, R7 and R8, grade the nominal
case (0 ppm, 50 % duty, 50 ps rise and fall, zero jitter) and every
combination in the table.

| Input parameter | Grading values |
|---|---|
| Mean reference frequency relative to 200 MHz / N | −100 and +100 ppm |
| Duty cycle | 45 and 55 % |
| 10–90 % rise time and fall time, varied independently | Ideal step and 100 ps each |
| RMS reference edge jitter | 0 and 5 ps |

Model 5 ps jitter as independent, zero-mean Gaussian time displacements of
the reference edges. Use zero reference jitter for R7 and R8 to isolate
quantization. For R4 use the same waveform cases at exactly 0 ppm. A case
can be covered by a documented conservative bound for that requirement,
operating point and PVT condition. This includes a bound on the ideal edge
limit if the simulator requires a finite edge time. Grade any identified
worse interior case too. Record the input settings and the evidence for any
case covered by a bound.

**Stretch, not baseline and not graded for acceptance:** a 400 MHz output, or
fractional-N. Neither widens the table above, and neither may drive the
architecture before the baseline closes.

## 2. Conditions

- **Grading grid (45 points):** process `tt/ff/ss/fs/sf` (ngspice sections
  `mos_tt`, `mos_ff`, `mos_ss`, `mos_fs`, `mos_sf`) × supply 1.08 / 1.20 /
  1.32 V × temperature −40 / 27 / 125 °C. A missing or failed point is a
  failure of the row, not a gap in coverage.
- **Output load:** 20 fF on the output clock.
- **Supply:** one ideal core supply. Supply noise is not part of any limit.
- **Basis:** a row is graded only on post-layout (extracted) results.
  Pre-layout results may be recorded and must be labelled "pre-layout, not
  graded".

## 3. Requirements

| ID | Requirement and limit | Applicable conditions | Grading evidence |
|---|---|---|---|
| R1 Frequency | Locked mean output frequency within ±0.1 % of `N × f_ref`, averaged over ≥ 10 µs. With R10's reference this is approximately 200 MHz ± 0.11 % | All 17 operating points, 45 points | Closed-loop model (§5) |
| R2 Lock time | ≤ 20 µs to within ±0.5 % frequency error (§4) | Reset and both DCO steps at all 17 operating points, plus reconfiguration cases in §4, at all 45 points | Closed-loop model (§5), RTL cocotb for the digital behaviour |
| R3 Period jitter | RMS ≤ 1.0 % of the nominal 5.000 ns output period (50 ps) | Locked, all 17 operating points, 45 points | Recipe in §5 |
| R4 Active power | ≤ 2.0 mW, whole block | 200 MHz, `tt`, 1.20 V, 27 °C, 20 fF, N = 4, 8 and 20 (§6) | Extracted SPICE plus activity-annotated digital power |
| R5 DCO coverage | `f_min ≤ 180 MHz` and `f_max ≥ 220 MHz`; no frequency gap between adjacent coarse bands | 45 points | Extracted DCO SPICE over the codes |
| R6 DCO resolution | Effective fine step, as a change in output period, ≤ 20 ps (≤ 0.4 % in frequency at 200 MHz); frequency monotonic with code within each coarse band | Codes producing 180–220 MHz, 45 points | Extracted DCO SPICE; every non-monotonic step listed |
| R7 Detector quantization budget | Period jitter caused by detector quantization ≤ 10 ps RMS, with no dead zone that by itself breaks R2 or R3 | Locked, all 17 operating points, 45 points | Extracted detector SPICE, then the §5 model with only detector quantization enabled |
| R8 DCO quantization budget | Period jitter caused by DCO code quantization and dither ≤ 10 ps RMS | Same as R7 | §5 model with only DCO quantization enabled |
| R9 Implementation | Only `sg13g2_stdcell` cells. No custom analog devices, no `cap_cmim` loop filter. DCO and detector delay elements keep `dont_touch` / size-only constraints | Final netlist and layout | Netlist audit of every instance master; audit of preserved instances after synthesis and routing |
| R10 Reference | Stimulus envelope and grading cases in §1 | Testbench and model inputs for R1–R4, R7 and R8 | Applied settings and evidence for any cases covered by bounds |
| R11 DRC | Zero violations | Final layout | `klt drc` report |
| R12 LVS | Gate-level match, including power and ground connectivity on every instance | Final layout | `klt lvs` report |
| R13 STA | No setup, hold, transition or capacitance violations; no unconstrained endpoint in the digital controller | All 17 modes in the shipped Liberty views: typ 1.20 V 25 °C, slow 1.08 V 125 °C, fast 1.32 V −40 °C | STA report on the routed, extracted design with the clock constraints in §7 |
| R14 Extracted SPICE | DCO and detector results come from extracted netlists | 45 points | Committed decks and results under `sim/` |

Stretch values, reported if pursued and never a substitute for a baseline
limit: jitter ≤ 25 ps RMS, lock time ≤ 5 µs, power ≤ 1.0 mW.

## 4. Lock measurement (R2)

- **Reset.** Start at reset release with supply and reference already stable
  and no state retained from an earlier lock. Repeat for at least 8 reference
  phases evenly spaced over one reference period.
- **Reconfiguration.** Start by switching a locked block to another supported
  `(f_ref, N)` pair. Test at least N = 4 to N = 20 and N = 20 to N = 4, with
  a nominal reference waveform at the source and the R10 cases at the
  destination.
- **DCO step.** At each operating point start with a locked block.
  Multiply the DCO frequency at every tuning code by 1.05 in one run and
  by 0.95 in a separate run, beginning at the step event and continuing
  through the end of observation. Use the scaled curve for every subsequent
  code. Keep the reference and divider fixed.
- **Window coverage.** Set `f_target = N × f_ref` using the post-event
  divider and mean reference frequency, and `T_target = 1 / f_target`.
  Evaluate trailing 1 µs windows starting with the window that ends 1 µs
  after the event. Advance the end by one mean reference period and also
  evaluate a window ending exactly at the end of observation. A window is
  valid if it contains at least two rising output crossings of VDD/2, with
  the first within `2 × T_target` of its start and the last within
  `2 × T_target` of its end. Include crossings on the window boundaries.
- **Frequency error.** Divide the number of complete periods between the
  first and last crossings in the window by the elapsed time between those
  crossings. Compare that frequency with `f_target`.
- **Stop.** `t_lock` is the earliest window **end** for which that window and
  every later window through the end of observation are valid and within
  ±0.5 %. Apply the same rule during reacquisition with the DCO step active.
- **Pass.** Observe for at least 40 µs from the event and require
  `t_lock − start ≤ 20 µs` in every run. For jittered references, run at
  least 10 independent seeds. Record the event time, observation end and
  first sustained passing window end for each run. A run with no qualifying
  window fails.

At N = 4 with a nominal reference, a reset trace with its first output edge
at 20.500 µs and exact 5 ns periods thereafter first qualifies at 21.500 µs
and fails. With the first edge at reset release and the same 5 ns periods,
it qualifies at 1.000 µs and passes. An oscillator held at its pre-step code
produces 210 MHz or 190 MHz for the two persistent steps from 200 MHz and
fails to reacquire in either run. The [synthetic lock cases](../verification/test_lock_measurement.py)
exercise these traces and boundary cases.

## 5. Jitter verification recipe (R3, R1, R2, R7, R8)

1. **Extract** the placed and routed DCO and detector with parasitics.
2. **Characterize the DCO** in ngspice at each of the 45 points: period versus
   every coarse and fine code used (the table is used as measured, including
   non-monotonic steps), and response delay to a code change.
3. **Characterize DCO noise** at each of the 45 points, including thermal and
   flicker noise, as a per-period random jitter with its accumulation and
   correlation across periods. Calibrate injected sources to device noise
   and record the calibration (item C4 in DR-0001).
4. **Characterize the detector** in ngspice at each of the 45 points: transfer
   curve or decision threshold, offset, dead zone, and thermal and flicker
   noise. Record the noise calibration and account for the R10 input
   waveform cases in the detector data or their bounds.
5. **Closed-loop model:** an event-driven, edge-by-edge time-domain model using
   the data from steps 2–4, the RTL's fixed-point filter, divider, code
   mapping, dither and loop latency (checked against the RTL), and the R10
   reference cases. Include calibrated thermal and flicker noise and their
   effect through the loop in the periods used to grade R3. Use the
   quantizers themselves to model quantization.
6. **Model check.** At `tt`, 1.20 V, 27 °C, N = 8 and the nominal R10
   waveform, the noiseless model and a closed-loop transistor-level or
   gate-plus-extracted co-simulation agree on locked mean frequency within
   0.1 % and on period standard deviation within 5 ps.
7. **Sampling:** after lock (§4), discard a further 20 µs, then take every
   consecutive output period, at least 10 000 per seed and at least 10
   independent seeds, for each graded reference case at every one of the 45
   points and 17 operating points. A period is the time between successive
   rising crossings of VDD/2.
8. **Calculate** per seed `σ = sqrt( Σ (T_i − T_mean)² / (M − 1) )`. The
   figure for each grid point, operating point and reference case is the
   largest σ over its seeds. Periodic correction patterns and limit cycles
   are included.
9. **Pass:** every R3 figure from the model with recorded thermal and
   flicker noise calibration must be ≤ 50.0 ps (1.0 % of the 5.000 ns nominal
   period). A run that does not lock is a failure. For R7 use the same
   calculation and a 10 ps limit with detector quantization and a
   continuously tunable DCO with its code dither disabled. For R8 use an
   ideal detector and include DCO code quantization and dither in the
   10 ps limit. Disable device noise and reference jitter for both runs.

Delays from RTL behavioural simulation are never reported as jitter.

## 6. Power measurement (R4)

- **Scope.** Include every cell of the block (DCO, detector, divider, filter,
  lock detector, internal clock and output buffers), including leakage. The
  reference source and the 20 fF load's external receiver are excluded; the
  current that charges the load is included.
- **Conditions.** Grade with the loop locked at 200 MHz, `tt`, 1.20 V, 27 °C
  and the R4 reference cases from §1.
- **Averaging.** After lock, take mean supply current × 1.20 V over a whole
  number of reference periods spanning at least 10 µs.
- **Method.** Use extracted SPICE for the DCO and detector plus
  activity-annotated power analysis of the routed digital logic (activity
  from gate-level simulation of the locked loop). Record both parts and
  their sum for each reference case and each of N = 4, 8 and 20. Each sum
  must meet R4.

## 7. STA clock constraints (R13)

- Analyze every supported divider setting in each of the three R13 Liberty
  views. Constrain the reference clock using that mode's fastest supported
  frequency, `(200 MHz / N) × 1.0001`. Cover the R10 duty and slew envelope
  on paths whose timing depends on it.
- Constrain the DCO clock to the shortest period the active digital logic
  can encounter in that mode and view. Include acquisition and the persistent
  steps in §4. The period constraint must also cover the upper end of R1,
  `1 / (200 MHz × 1.0001 × 1.001)` or shorter. Document the period bound and
  the clock uncertainty used for jitter.
- Derive generated clocks from their implemented source clocks, using the
  actual divide ratio and edge relationships for each mode. Report the
  mode, Liberty view, clock sources, periods, generated clock relationships,
  uncertainty and R13 timing results.
