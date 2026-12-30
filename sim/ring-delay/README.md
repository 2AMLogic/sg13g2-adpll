# ring-delay

Five-stage `sg13g2_stdcell` ring (`nand2_1` enable + 4 x `inv_1`), schematic
netlist, no wire parasitics. It exists to prove the cell views and models
simulate and switch with corner; it is not a DCO design or a performance result.

## Method

Transient, 1 ps step, 6 ns. The ring is held by `en` = 0 and released at
200 ps. `period_s` is (8th - 3rd rising crossing of VDD/2 at `osc`) / 5;
`stage_delay_s` is `period_s` / 10 (two transitions through each of 5 stages),
an average of rise and fall delays of a mixed nand/inv chain.
`swing_ratio` is peak-to-peak `osc` / VDD from 1 ns to 6 ns.

## Smoke result: tt, 1.20 V, 27 C (simulated)

| Measurement | Value |
|---|---|
| period | 299.45 ps (3.339 GHz) |
| stage delay | 29.94 ps |
| swing / VDD | 1.165 (oscillating, with overshoot) |

From record [`records/20261230-163441-f7e43d8.md`](records/20261230-163441-f7e43d8.md) (all 45 points pass;
ngspice 47 on the klt batch fleet, IHP-Open-PDK 0.3.0). Replay the point from
`sim/`: `python3 -m harness.cli run ring-delay --corners mos`, then read
`tt_27c_1.20v`.

## Negative control (selftest)

Run 2026-12-30 from `sim/`, on the fleet:

```
$ python3 -m harness.cli selftest ring-delay --corners mos     # exit 0
normal grid execution: {'backend': 'klt batch', 'job_id': 'klt-sim-37d452234ead', 'engine_version': '47', 'runner_klt_version': '0.10.9', 'pdk_match': 'required'}
sabotaged grid execution: {'backend': 'klt batch', 'job_id': 'klt-sim-0225575fea7f', 'engine_version': '47', 'runner_klt_version': '0.10.9', 'pdk_match': 'required'}
normal: 45 distinct points ok; max process spread at matched V/T: period_s 46.540662521721984%, stage_delay_s 46.54066252172199%, swing_ratio 4.143684627348066%
sabotaged: 45 distinct points ok; max process spread at matched V/T: period_s 0.0%, stage_delay_s 0.0%, swing_ratio 0.0%
ok: corner switching demonstrably changes the simulated result
```
