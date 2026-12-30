# sim

SPICE testbenches, the PVT harness and recorded results.
Harness internals: [harness/README.md](harness/README.md).

## Setup

1. **PDK**: IHP-Open-PDK release **v0.3.0**, laid out as
   `$PDK_ROOT/ihp-sg13g2/`, with the compiled OSDI models in
   `libs.tech/ngspice/osdi/`. `2AMLogic/klayout-tools`'
   `scripts/fetch-ihp-sg13g2.sh` installs it.
2. **Revision marker**: the harness reads the version from
   `ihp-sg13g2/.fetched-version` (first line, `0.3.0`). The fetch script
   writes it. For a hand-made install, create it only after confirming the
   tree is the v0.3.0 release; without it preflight fails as `unknown`.
3. **Location**: found automatically under `~/share/pdk` and the other
   standard roots. Otherwise `export PDK_ROOT=...` (with `PDK=ihp-sg13g2`),
   or `export SG13G2_PDK_PATH=/path/to/ihp-sg13g2`.
4. **Tools**: ngspice **44 or newer** (needed for the OSDI v0.4 models; 47
   used here), Python 3.10+. Fleet runs also need `klt`.

Pins are in [toolchain.json](toolchain.json); required files and cells in
[pdk.json](pdk.json). Before anything is simulated the harness fails on a
missing file or cell view (no override), and on a wrong or unknown PDK
revision or an old ngspice (`--allow-toolchain-drift` overrides these two and
records that it did).

## Standard-cell views

All under `libs.ref/sg13g2_stdcell/`. Use the matching set:

| Use | View |
|---|---|
| SPICE simulation | `spice/sg13g2_stdcell.spice`, with `libs.tech/ngspice/models/cornerMOSlv.lib` (`mos_tt`/`mos_ff`/`mos_ss`/`mos_fs`/`mos_sf`) |
| Liberty, typical (pairs with `mos_tt`) | `lib/sg13g2_stdcell_typ_1p20V_25C.lib` |
| Liberty, slow (pairs with `mos_ss`) | `lib/sg13g2_stdcell_slow_1p08V_125C.lib` |
| Liberty, fast (pairs with `mos_ff`) | `lib/sg13g2_stdcell_fast_1p32V_m40C.lib` |
| Place and route | `lef/sg13g2_tech.lef`, `lef/sg13g2_stdcell.lef` |
| Gate-level simulation | `verilog/sg13g2_stdcell.v` |

`fs`/`sf` have no Liberty view. Liberty typical is characterized at 25 °C
while the SPICE nominal point is 27 °C.

## Replay

```sh
cd sim
python3 -m harness.cli list
python3 -m harness.cli run ring-delay --corners mos        # 45 points, writes a record
python3 -m harness.cli selftest ring-delay --corners mos   # 2 x 45 points, writes nothing
python3 -m unittest discover -s tests -t .                 # preflight negative cases
```

`--backend` selects where a grid runs. `auto` (default) submits to the klt
batch fleet when `KLT_SIM_BACKEND=batch` and runs local ngspice otherwise;
`local` and `fleet` force it. A fleet run composes the same decks with
`$PDK_ROOT`-relative paths, submits them as one `klt sim` `decks` request with
`--require-pdk-match`, and parses and grades the logs exactly as a local run
does. It never falls back to local execution. On the shared AWS dispatch
workers, grids must use the fleet.
