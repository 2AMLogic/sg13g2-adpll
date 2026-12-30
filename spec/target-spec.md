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

**Reference stimulus** (condition for every row): frequency within the support
rule, duty cycle 45–55 %, 10–90 % rise and fall ≤ 100 ps, white edge jitter
≤ 5 ps RMS.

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
| R1 Frequency | Locked mean output frequency within ±0.1 % of `N × f_ref`, averaged over ≥ 10 µs. With R10's reference this is 200 MHz ± 0.11 % | All 17 operating points, 45 points | Closed-loop model (§5) |
| R2 Lock time | ≤ 20 µs to within ±0.5 % frequency error (§4) | All 17 operating points, 45 points, from reset and from a step | Closed-loop model (§5), RTL cocotb for the digital behaviour |
| R3 Period jitter | RMS ≤ 1.0 % of the output period: ≤ 50 ps at 200 MHz | Locked, all 17 operating points, 45 points | Recipe in §5 |
| R4 Active power | ≤ 2.0 mW, whole block | 200 MHz, `tt`, 1.20 V, 27 °C, 20 fF, N = 4, 8 and 20 (§6) | Extracted SPICE plus activity-annotated digital power |
| R5 DCO coverage | `f_min ≤ 180 MHz` and `f_max ≥ 220 MHz`; no frequency gap between adjacent coarse bands | 45 points | Extracted DCO SPICE over the codes |
| R6 DCO resolution | Effective fine step, as a change in output period, ≤ 20 ps (≤ 0.4 % in frequency at 200 MHz); frequency monotonic with code within each coarse band | Codes producing 180–220 MHz, 45 points | Extracted DCO SPICE; every non-monotonic step listed |
| R7 Detector quantization budget | Period jitter caused by detector quantization ≤ 10 ps RMS, with no dead zone that by itself breaks R2 or R3 | Locked, all 17 operating points, 45 points | Extracted detector SPICE, then the §5 model with only detector quantization enabled |
| R8 DCO quantization budget | Period jitter caused by DCO code quantization and dither ≤ 10 ps RMS | Same as R7 | §5 model with only DCO quantization enabled |
| R9 Implementation | Only `sg13g2_stdcell` cells. No custom analog devices, no `cap_cmim` loop filter. DCO and detector delay elements keep `dont_touch` / size-only constraints | Final netlist and layout | Netlist audit of every instance master; audit of preserved instances after synthesis and routing |
| R10 Reference | As "Reference stimulus" in §1 | Testbench input | The testbench states the values it applies |
| R11 DRC | Zero violations | Final layout | `klt drc` report |
| R12 LVS | Gate-level match, including power and ground connectivity on every instance | Final layout | `klt lvs` report |
| R13 STA | No setup, hold, transition or capacitance violations; no unconstrained endpoint in the digital controller | The shipped Liberty views: typ 1.20 V 25 °C, slow 1.08 V 125 °C, fast 1.32 V −40 °C | STA report on the routed, extracted design |
| R14 Extracted SPICE | DCO and detector results come from extracted netlists | 45 points | Committed decks and results under `sim/` |

Stretch values, reported if pursued and never a substitute for a baseline
limit: jitter ≤ 25 ps RMS, lock time ≤ 5 µs, power ≤ 1.0 mW.

## 4. Lock measurement (R2)

- **Start, reset case:** the instant reset is released, with supply and
  reference already stable and no state retained from an earlier lock. Repeat
  for at least 8 reference phases evenly spaced over one reference period.
- **Start, step case:** (a) the instant a locked block is switched to another
  supported `(f_ref, N)` pair, at least between N = 4 and N = 20 in both
  directions; and (b) the instant a locked DCO is disturbed so that its
  frequency at the held code shifts by +5 % and, separately, −5 %.
- **Frequency error:** for a 1 µs window starting at time `t`, the number of
  whole output periods beginning in the window divided by their total
  duration, compared with `N × f_ref`. The window slides by at most one
  reference period. It is this long so that jitter within R3 does not by
  itself leave the lock band.
- **Stop:** `t_lock` is the earliest window start after the start event from
  which every later window is within ±0.5 %.
- **Observation window:** at least 40 µs from the start event.
- **Pass:** `t_lock − start ≤ 20 µs` in every run. A run that leaves the band
  again, or never enters it, fails. A `lock` flag alone is not evidence.

## 5. Jitter verification recipe (R3, R1, R2, R7, R8)

1. **Extract** the placed and routed DCO and detector with parasitics.
2. **Characterize the DCO** in ngspice at each of the 45 points: period versus
   every coarse and fine code used (the table is used as measured, including
   non-monotonic steps), and response delay to a code change.
3. **Characterize DCO noise** at each of the 45 points as a per-period random
   jitter, with its accumulation over periods. ngspice has no periodic-noise
   analysis and ordinary transient analysis injects no device noise, so the
   injected sources must be calibrated to the device noise and the calibration
   recorded (item C4 in DR-0001). Flicker noise is included, or its omission is
   quantified and stated. Without a recorded calibration R3 is not graded.
4. **Characterize the detector** in ngspice at each of the 45 points: transfer
   curve or decision threshold, offset, dead zone and noise.
5. **Closed-loop model:** an event-driven, edge-by-edge time-domain model using
   the data from steps 2–4, the RTL's fixed-point filter, divider, code
   mapping, dither and loop latency (checked against the RTL), and the R10
   reference jitter. Quantization is modelled by the quantizers themselves and
   is not added afterwards as an independent noise term.
6. **Model check:** at `tt`, 1.20 V, 27 °C, N = 8, the noiseless model and a
   closed-loop transistor-level or gate-plus-extracted co-simulation agree on
   locked mean frequency within 0.1 % and on period standard deviation within
   5 ps.
7. **Sampling:** after lock (§4), discard a further 20 µs, then take every
   consecutive output period, at least 10 000 per seed and at least 10
   independent seeds, at every one of the 45 points and 17 operating points.
   A period is the time between successive rising crossings of VDD/2.
8. **Calculate** per seed `σ = sqrt( Σ (T_i − T_mean)² / (M − 1) )`. The
   figure for a grid and operating point is the largest σ over its seeds.
   Periodic correction patterns and limit cycles are included.
9. **Pass:** every figure ≤ 50.0 ps (1.0 % of the 5.000 ns nominal period).
   A run that does not lock is a failure. R7 and R8 use the same calculation
   with all other noise and quantization sources disabled (the other quantity
   ideal), limit 10 ps.

Delays from RTL behavioural simulation are never reported as jitter.

## 6. Power measurement (R4)

- Scope: every cell of the block (DCO, detector, divider, filter, lock
  detector, internal clock and output buffers), including leakage. The
  reference source and the 20 fF load's external receiver are excluded; the
  current that charges the load is included.
- Conditions: locked at 200 MHz, `tt`, 1.20 V, 27 °C.
- Averaging: after lock, mean supply current × 1.20 V over a whole number of
  reference periods spanning at least 10 µs.
- Method: extracted SPICE for DCO and detector plus activity-annotated power
  analysis of the routed digital logic (activity from gate-level simulation of
  the locked loop). Both parts and their sum are recorded. N = 4, 8 and 20 must
  each pass.
