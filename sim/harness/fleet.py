"""Run a PVT grid on the klt batch fleet.

The harness composes the same per-point decks it would run locally (with
portable PDK paths) and hands them to ``klt sim`` as a ``decks`` request, so
klt is only the transport: measurements are parsed and graded here exactly as
for a local run. There is no fallback to local execution.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from . import toolchain as toolchain_mod
from .runner import PointResult, absolute_path, compose_deck, grade_output

CAPACITY_WAIT_S = 600
#: Long-transient grids (a manifest ``timeout_s``) are split so each batch job
#: stays under the fleet's 3600 s whole-job ceiling.
LONG_DECKS_PER_JOB = 15
LONG_JOB_TIMEOUT_S = 3500


class FleetError(RuntimeError):
    """The submission produced no usable report; nothing was graded."""


def build_request(tb, pdk, points, workdir: Path, num_threads: int = 0,
                  timeout_s: int = 300) -> Path:
    """Write the decks, the netlist fragment and the request into ``workdir``."""
    workdir.mkdir(parents=True, exist_ok=True)
    if tb.timeout_s is not None:
        timeout_s = tb.timeout_s
    (workdir / tb.netlist.name).write_bytes(tb.captured_netlist())
    decks = []
    for point in points:
        name = f"{point.corner_id}.spice"
        (workdir / name).write_text(
            compose_deck(tb, pdk, point, num_threads=num_threads, portable=True))
        decks.append({"id": point.corner_id, "deck": name, "timeout_s": timeout_s})
    request = workdir / "request.json"
    body = {"models": {"pdk": pdk.variant}, "decks": decks}
    if tb.timeout_s is not None:
        body["batch"] = {"max_units_per_job": LONG_DECKS_PER_JOB,
                         "job_timeout_s": LONG_JOB_TIMEOUT_S}
    request.write_text(json.dumps(body, indent=2) + "\n")
    return request


def run_grid_fleet(tb, pdk, points, workdir: Path, log_dir: Path | None = None,
                   num_threads: int = 0) -> tuple[list[PointResult], dict]:
    """Submit ``points`` as one batch job; returns (results, execution info)."""
    if not shutil.which("klt"):
        raise FleetError("klt is not on PATH; use --backend local")
    workdir = absolute_path(workdir)
    log_dir = workdir if log_dir is None else absolute_path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    request = build_request(tb, pdk, points, workdir, num_threads)
    outdir, report_path = workdir / "klt", workdir / "klt-report.json"
    command = [
        "klt", "sim", str(request), "--backend", "batch", "-o", str(outdir),
        "--report-out", str(report_path), "--require-pdk-match",
        "--wait-for-capacity", str(CAPACITY_WAIT_S), "--format", "json",
    ]
    proc = subprocess.run(command, capture_output=True, text=True, check=False)
    try:
        report = json.loads(report_path.read_text())
        units = {unit["id"]: unit for unit in report["units"]}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise FleetError(
            f"klt sim exited {proc.returncode} without a deck report:\n"
            f"{(proc.stderr or proc.stdout)[-2000:]}") from exc

    remote = report.get("environment", {}).get("remote", {})
    execution = {
        "backend": "klt batch",
        "job_id": remote.get("job_id"),
        "engine_version": report.get("environment", {}).get("engine_version"),
        "runner_klt_version": remote.get("runner_klt_version"),
        "pdk_match": "required",
    }
    floor = toolchain_mod.load_pins().get("ngspice_min_major")
    return [
        _grade(tb, point, units.get(point.corner_id), workdir, outdir, log_dir, floor)
        for point in points
    ], execution


def _grade(tb, point, unit, workdir, outdir, log_dir, floor) -> PointResult:
    deck = workdir / f"{point.corner_id}.spice"
    if log_dir != workdir:
        deck = Path(shutil.copy(deck, log_dir))
    log = log_dir / f"{point.corner_id}.log"
    output = ""
    for stream in ("stdout", "stderr"):
        name = (unit or {}).get(stream)
        if name and (outdir / name).is_file():
            output += (outdir / name).read_text(errors="replace") + "\n"
    log.write_text(output)
    refs = {"deck": deck.name, "log": log.name, "deck_path": deck, "log_path": log}

    version = str((unit or {}).get("engine_version") or "")
    major = version.removeprefix("ngspice-").split(".")[0].split("+")[0]
    problem = ""
    if unit is None:
        problem = "the fleet report has no unit for this point"
    elif unit.get("status") != "pass":
        codes = ", ".join(str(d.get("code")) for d in unit.get("diagnostics") or [])
        problem = f"fleet unit status {unit.get('status')} ({codes})"
    elif floor and (not major.isdigit() or int(major) < floor):
        problem = f"worker ngspice {version or 'unknown'!r} is below the pinned {floor}"
    if problem:
        return PointResult(point=point, status="error", message=problem,
                           seconds=float((unit or {}).get("duration_s") or 0), **refs)
    return grade_output(tb, point, output, unit.get("exit_code"),
                        float(unit.get("duration_s") or 0), refs)
