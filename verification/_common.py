"""Shared helpers for the ADPLL block tests."""

import cocotb
from cocotb.clock import Clock


def start_clock(sig, period_ns=10):
    cocotb.start_soon(Clock(sig, period_ns, units="ns").start())


def from_signed(v, bits):
    return v & ((1 << bits) - 1)
