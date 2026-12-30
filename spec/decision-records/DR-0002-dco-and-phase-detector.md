# DR-0002: DCO structure and phase detector (pre-layout)

Status: proposed

- Issue: #3. Changes no spec row or bound.
- **Every number here is pre-layout** schematic SPICE: no wire parasitics, no
  device or supply noise, no mismatch. None of it is jitter.
- Limits are the **draft** README rows (#1 is open). Nothing below is a
  compliance claim.

## Links

| Item | Where |
|---|---|
| Netlist source (edit this) | [`design/gen.py`](../../design/gen.py) |
| Structural Verilog | [`rtl/adpll_dco.v`](../../rtl/adpll_dco.v), [`rtl/adpll_bbpd.v`](../../rtl/adpll_bbpd.v) |
| SPICE subcircuits | [`design/dco.spice`](../../design/dco.spice), [`design/bbpd.spice`](../../design/bbpd.spice) |
| `dont_touch` constraints | [`flow/dont_touch.tcl`](../../flow/dont_touch.tcl) |
| Testbenches | `sim/{dco-fine,dco-coarse-low,dco-coarse-high,bbpd,bbpd-power}/testbench/` |
| Records and logs | the `records/` and `corners/` directories beside each testbench |
| Every per-point table | [`sim/dco-pd-results.md`](../../sim/dco-pd-results.md), from [`sim/analyze.py`](../../sim/analyze.py) |

All five experiments ran on the 45-point grid (`tt/ff/ss/fs/sf`, 1.08/1.20/1.32 V,
-40/27/125 C). No point is missing or failed.

## Decision 1: DCO

A ring of one `nand2_1` enable gate, a coarse bank and a fine bank, with a
`buf_4` output buffer.

- **Coarse:** a 64-stage `nand2_1` lattice delay line with turn-back position
  `k` (delay `2k+2` NAND delays). Unused stages do not toggle.
  *Rejected:* a tapped line with a mux tree, whose tap-to-tap delay depends on
  the mux path and is not monotonic by construction.
- **Fine:** four stages, each an `inv_8` plus eight switchable `einvn_2`
  (32 thermometer units, interleaved across stages). The 5-bit code reaches
  `f = 0..31`.
  *Sized from single-point tt probes (not recorded evidence):* weaker fixed
  drivers gave a fine range over twice the coarse step and larger first steps;
  `inv_16` gave a range smaller than the coarse step, which leaves gaps.
  `nand2` load switching was not tried.
- **Code mapping** (decoder not yet written): `k = 63 - code[13:8]`,
  `f = code[7:3]`, `code[2:0]` dither. Higher code is faster, as
  `adpll_ctrl` expects.

## Decision 2: bang-bang phase detector

Two `dfrbpq_1`: `ref_clk` samples `fb_clk`, a second flop retimes. The wrapper
drives `pd_err = -64` (feedback early) or `+64`, which with `KP_SHIFT = 3` moves
`code` by one fine unit. A magnitude of 1 would not work: `err >>> 3` gives 0
for +1 and -1 for -1.

Compared against a delay-line TDC with a two-`inv_1` tap:

| | bang-bang | TDC |
|---|---|---|
| Resolution | 1 bit; boundary -157..-49 ps (D minus CLK) | tap 39..95 ps |
| Hardware | 2 flops | about 53..128 taps to span 5 ns, plus flops and encoder (estimate) |
| Power at 50 MHz | 3.7..6.3 uW (simulated) | not simulated |
| Quantization period jitter (estimate) | 13..30 ps toggle, up to 91 ps bound | at most 7 ps from the detector, plus DCO step |

**The TDC is better on the jitter estimate.** The bang-bang detector is chosen
for its size, its single timing element and because it needs no tap
calibration or encoder. Only the tap delay of the TDC was simulated, not a
TDC. Revisit this choice if the closed-loop model cannot fit the jitter budget.

It gives no frequency information, so frequency acquisition needs a separate
coarse-search block. That block does not exist, and lock time is not assessed.

## Results

### Frequency range: covers 200 MHz at all 45 points

| | worst value | point | margin to 200 MHz |
|---|---|---|---|
| highest f_min (k=63, f=0) | 105.6 MHz | ff, -40 C, 1.32 V | 47 % |
| lowest f_max (k=0, f=31) | 605 MHz | ss, -40 C, 1.08 V | 202 % |

Required margin: **f_max >= 260 MHz (+30 %)** and **f_min <= 180 MHz (-10 %)**.
Wire capacitance only slows the ring, so the fast end needs room for routing
load; the slow end only has to absorb model error and mismatch. These are
chosen allowances, not derived ones. All 45 points meet both. The range is far
wider than needed, so the lattice can probably be shortened after extraction.

### Coarse bands: no gaps, but every carry is non-monotonic

- Simulated pairs: `k` = 0/1, 4/5, 16/17, 32/33, 62/63, each at `f` = 0 and 31.
  The other 58 pairs were **not simulated**; they are assumed to behave the
  same because the lattice stages are identical.
- Coarse step 134..447 ps of period. No frequency gap in any simulated pair.
- Adjacent bands overlap by 23.6..85.1 ps. So the plain binary code is
  **non-monotonic at every simulated carry** (225 of 225): going from
  `(k+1, f=31)` to `(k, f=0)` lengthens the period by the overlap. The
  per-point, per-carry list is the overlap table in the results file.
- Needed before closing the loop: freeze `k` after acquisition, or a decoder
  that skips the overlapped codes.

### Fine bank: monotonic at every simulated step

- All levels `f` = 0..32 at `k` = 4: no non-monotonic step at any point.
- Step 1.7..30.4 ps; mean 5.4..12.9 ps (`K_DCO` 215..517 kHz per step at
  200 MHz). Steps are very non-linear: at tt, 27 C, 1.20 V, 17.6 ps at `f` = 0 against
  3.6 ps for the last code-reachable step.
- At 20 of 45 points the largest step exceeds 20 ps.
- The smallest steps were checked at tt, 27 C, 1.20 V with a 2 ps time step
  against the recorded 5 ps: `f` = 27/28, 30/31 and 31/32 agree within 0.05 ps
  (local probe, not a record). Other points were not checked this way.
- The fine range at other `k` is 0.95..1.36 times that at `k` = 4.
- Periods at `k` = 4 in `dco-fine` (6-stage lattice, 5 ps step) and
  `dco-coarse-low` (19-stage, 10 ps) differ by at most 5.3 ps, so compare
  small differences only within one experiment.

### Power

At 200 MHz, tt, 27 C, 1.20 V: DCO 255 uW (interpolated between simulated codes,
including buffer and load) plus detector 4.6 uW = **260 uW, 13 % of the 2.0 mW
whole-block limit**. Divider, loop filter, decoder and wiring are not included.
DCO power over the grid is 157..457 uW.

### Detector window

- Boundary -157..-49 ps: `fb_clk` must lead `ref_clk` by that much to be read
  as early. This is a static phase offset, not a frequency error.
- The boundary moves by up to 34 ps with the previous state of `Q`.
- Each sweep (2 ps grid) has one captured-to-missed transition, so no dead zone
  wider than the grid for a given previous state. Metastability and noise are
  not simulated.

### Quantization contribution to period jitter (estimate, budget 50 ps)

With one fine level of proportional step (`b` = 1) and a loop delay of `D` = 2
reference cycles, the limit cycle stays within `(1+D)·b` levels of lock. Each
period then deviates from the target by at most `(1+D)·b·dT`, which bounds the
RMS. A plain `+-b` toggle gives `b·dT`.

- With the largest step at each point: toggle 12.9..30.4 ps; bound
  38.7..91.2 ps. **The bound exceeds 50 ps at 34 of 45 points.**
- With the mean step: bound 16..39 ps.

So the pre-layout data does **not** show that quantization fits the jitter
budget. It depends on where in the fine bank lock falls (the large steps are at
low `f`), on `D`, and on the gains. No closed-loop simulation was run. `D` = 2
is assumed, not measured.

## Needs post-layout extraction or further work

- **Fine-step monotonicity.** Routing RC on the shared fine nodes can change
  step size and order. Repeat every level after extraction.
- **Jitter.** Extracted netlist, device noise and a closed-loop model.
- Frequency range and coarse overlap with wire load; all 63 adjacent pairs.
- Mismatch (Monte Carlo) on fine steps and on the detector boundary.
- Supply sensitivity between the three grid voltages.
- Decoder, frequency acquisition, and gain selection.
- #2's harness gained a `timeout_s` manifest key and fleet job splitting for
  these long transients.

## For #1

The open target-spec PR (#4) proposes a fine step of at most 20 ps. This DCO as
characterized would not meet that at 20 of 45 points. The proposal is not
ratified and nothing here is graded against it.

## Reproduce

```sh
python3 design/gen.py                 # regenerate netlists and testbenches
cd sim
python3 -m harness.cli run dco-fine   # likewise the other four experiments
python3 analyze.py > dco-pd-results.md
```
