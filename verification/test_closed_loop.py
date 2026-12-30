"""adpll_ctrl closed around a behavioral oscillator and phase detector.

Everything here is a behavioral model: the results say the digital control
loop closes, not that any physical DCO/TDC meets a frequency, jitter or
lock-time target. The model and numbers are documented in README.md.
"""

import cocotb
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from cocotb.utils import get_sim_time

from _common import from_signed, start_clock

T_REF_NS = 40.0                 # 25 MHz reference
N = 8                           # target 200 MHz
F_TARGET_HZ = N * 1e9 / T_REF_NS
ERR_W, CODE_W = 9, 14
MID = 1 << (CODE_W - 1)
K_DCO_HZ = 10e3                 # per code LSB
TDC_LSB_PS = 50.0
ERR_MAX, ERR_MIN = 255, -256
LOCK_TIMEOUT = 4000             # reference cycles from reset release
WINDOW = 256                    # reference cycles for the frequency check
FREQ_TOL = 1e-3                 # fractional, over WINDOW
UNLOCK_TIMEOUT = 200            # reference cycles after the disturbance


class Loop:
    """Oscillator: f = f_free + K_DCO * (code - MID), phase continuous.

    Detector: three-state phase/frequency detector with a time converter. The
    first edge of a pair (reference or divided feedback) is held until the
    other arrives; err = (t_fb - t_ref) / TDC_LSB, rounded and saturated. A
    repeat of the held edge (cycle slip) reads as full scale and keeps the
    original edge, so no slip count accumulates. The newest result is
    presented for one reference cycle.
    """

    def __init__(self, dut, offset):
        self.dut = dut
        self.f_free = F_TARGET_HZ * (1 + offset)
        self.dco_edges = 0
        self.pending = None  # (is_ref, time_ps) of the unmatched edge
        self.result = None
        self.errors = []

    async def oscillator(self):
        t_ps = float(get_sim_time("ps"))
        level = 0
        while True:
            code = self.dut.code.value
            code = int(code) if code.is_resolvable else MID
            freq = self.f_free + K_DCO_HZ * (code - MID)
            t_ps += 0.5e12 / freq  # ideal time kept unrounded
            await Timer(round(t_ps) - round(get_sim_time("ps")), units="ps")
            level ^= 1
            self.dut.dco_clk.value = level
            self.dco_edges += level

    async def edges(self, signal, is_ref):
        while True:
            await RisingEdge(signal)
            now = get_sim_time("ps")
            if self.pending is None:
                self.pending = (is_ref, now)
            elif self.pending[0] == is_ref:  # cycle slip
                self.result = ERR_MAX if is_ref else ERR_MIN
            else:
                lag = now - self.pending[1] if not is_ref else self.pending[1] - now
                self.result = min(max(round(lag / TDC_LSB_PS), ERR_MIN), ERR_MAX)
                self.pending = None

    async def detector(self):
        while True:
            await FallingEdge(self.dut.ref_clk)
            err, self.result = self.result, None
            self.dut.pd_valid.value = err is not None
            if err is not None:
                self.dut.pd_err.value = from_signed(err, ERR_W)
                self.errors.append(err)

    async def start(self):
        d = self.dut
        d.rst_n.value = 0
        d.n.value = N
        d.pd_valid.value = 0
        d.pd_err.value = 0
        d.dco_clk.value = 0
        start_clock(d.ref_clk, T_REF_NS)
        cocotb.start_soon(self.oscillator())
        for _ in range(4):
            await RisingEdge(d.ref_clk)
        await Timer(1, units="ns")
        d.rst_n.value = 1
        cocotb.start_soon(self.edges(d.ref_clk, True))
        cocotb.start_soon(self.edges(d.fb_clk, False))
        cocotb.start_soon(self.detector())

    async def wait_lock(self, value, limit):
        for cycle in range(1, limit + 1):
            await RisingEdge(self.dut.ref_clk)
            await Timer(1, units="ns")
            if int(self.dut.lock.value) == value:
                return cycle
        return None

    async def measure_frequency(self):
        """Mean oscillator frequency over WINDOW cycles; lock must hold."""
        await RisingEdge(self.dut.ref_clk)
        t0, n0 = get_sim_time("ps"), self.dco_edges
        for _ in range(WINDOW):
            await RisingEdge(self.dut.ref_clk)
            assert int(self.dut.lock.value) == 1, "lock dropped in the window"
        return (self.dco_edges - n0) / ((get_sim_time("ps") - t0) * 1e-12)


async def acquire(dut, offset):
    loop = Loop(dut, offset)
    await loop.start()
    assert int(dut.lock.value) == 0
    cycles = await loop.wait_lock(1, LOCK_TIMEOUT)
    assert cycles is not None, f"no lock within {LOCK_TIMEOUT} reference cycles"
    assert any(loop.errors), "the loop never saw a nonzero error"
    freq = await loop.measure_frequency()
    dut._log.info("BEHAVIORAL offset %+.1f%%: lock after %d ref cycles, "
                  "%.4f MHz over %d cycles, max |err| %d LSB",
                  offset * 100, cycles, freq / 1e6, WINDOW,
                  max(map(abs, loop.errors)))
    assert abs(freq / F_TARGET_HZ - 1) <= FREQ_TOL, f"frequency {freq} Hz"
    return loop


@cocotb.test()
async def test_acquires_from_slow_start(dut):
    await acquire(dut, -0.05)


@cocotb.test()
async def test_acquires_from_fast_start(dut):
    await acquire(dut, +0.05)


@cocotb.test()
async def test_lock_drops_out_of_tolerance(dut):
    loop = await acquire(dut, -0.05)
    loop.f_free -= 0.05 * F_TARGET_HZ  # oscillator steps out of tolerance
    cycles = await loop.wait_lock(0, UNLOCK_TIMEOUT)
    assert cycles is not None, "lock stayed asserted after a 5 % step"
    dut._log.info("BEHAVIORAL lock deasserted %d ref cycles after the step", cycles)


@cocotb.test()
async def test_unreachable_target_never_locks(dut):
    """Code range is +/- 8192 * 10 kHz = +/- 41 %; a -50 % start cannot lock."""
    loop = Loop(dut, -0.50)
    await loop.start()
    assert await loop.wait_lock(1, LOCK_TIMEOUT) is None
    # the loop did push the right way, it just cannot get there
    assert int(dut.code.value) > MID and min(loop.errors) >= 0
