# rtl

Digital control logic (Verilog). Ported from
[`2AMLogic/sky130-adpll`](https://github.com/2AMLogic/sky130-adpll) at commit
`c3a74244b80b2d77a108ad1b525f06c2373870ea`.

| File | Source path | Adaptation |
|---|---|---|
| `adpll_loop_filter.v` | `rtl/adpll_loop_filter.v` | comments only |
| `adpll_divider.v` | `rtl/adpll_divider.v` | comments only |
| `adpll_lock_detect.v` | `rtl/adpll_lock_detect.v` | comments only |
| `adpll_ctrl.v` | derived from `rtl/adpll_top.v` | renamed; `adpll_dco_code` removed, so the 14-bit `code` is the output (coarse/fine split depends on the DCO bank, #3) |

All widths, gains and lock thresholds are **provisional** upstream values.
Comments that referred to upstream spec rows were removed: no spec is ratified
here yet (#1).
