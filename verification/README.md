# verification

cocotb + Icarus suites for `rtl/`. CI (`.github/workflows/tests.yml`) runs
them on every pull request; any failure exits nonzero.

```sh
python3 -m venv .venv
.venv/bin/pip install -r verification/requirements.txt
.venv/bin/python verification/run_tests.py              # all suites
.venv/bin/python verification/run_tests.py closed_loop  # one suite
```

Block tests (`test_loop_filter.py`, `test_divider.py`,
`test_lock_detect.py`) come from `2AMLogic/sky130-adpll` commit
`c3a74244b80b2d77a108ad1b525f06c2373870ea`, same paths. Changes: the upstream
record-writing runner was replaced by `run_tests.py`, negative controls use
`expect_fail`, and a hand-computed PI response test was added. `_common.py` is
the upstream helper file without the marker function that runner needed.
[`../reuse.lock.json`](../reuse.lock.json) holds the pin and the SHA-256 of each
upstream file;
[DR-0003](../spec/decision-records/DR-0003-sky130-adpll-ports.md) gives the
reasons.

## Closed loop (`test_closed_loop.py`): behavioral only

| Item | Value |
|---|---|
| Reference / N / target | 25 MHz / 8 / 200 MHz |
| Oscillator | `f = f_free + 10 kHz x (code - 8192)`, linear, noiseless, phase continuous; code range about +/- 41 % |
| Detector | three-state phase/frequency detector, `err = (t_fb - t_ref) / 50 ps`, 9-bit saturating, at most one result per reference cycle |
| Gains | `KP_SHIFT = 0` (Kp = 1), `KI_SHIFT = 7` (Ki = 2^-7); chosen for this oscillator gain, **not** the RTL defaults |
| Starting offset | -5 % and +5 % |
| Lock criterion (RTL) | \|err\| <= 4 LSB (200 ps) for 64 samples; drops above 8 LSB |
| Acquisition timeout | 4000 reference cycles (160 us) |
| Frequency check | oscillator edges over 256 reference cycles after lock, within 0.1 % of N x f_ref, lock held throughout |
| Deassertion | a -5 % oscillator step must drop lock within 200 cycles |
| Negative case | -50 % start (outside code range) must never lock |

Observed (simulated, behavioral): lock after 711 cycles from -5 % and 825 from
+5 % (about 28 and 33 us); measured 200.0000 MHz; lock dropped 2 cycles after
the step.

**These are not performance results.** The specification's targets (including
lock time <= 20 us) are physical targets; this model has an idealized
oscillator and detector and untuned gains, so it neither meets nor fails them.
It shows only that the three blocks close a feedback loop with the right
polarity. Behavioral timing is never jitter.

## Synthetic specification cases

Run the [frequency acquisition and phase tracking cases](test_lock_measurement.py)
from the repository root:

```sh
python3 -m unittest discover -s verification -p test_lock_measurement.py -v
python3 -m unittest discover -s verification -p test_spec_summary.py -v
python3 -m doctest verification/README.md
```

The following synthetic cases give expected results for the R6, R7 and R4
grading rules in the [target specification](../spec/target-spec.md).

**R6, code reversal.** In this band, increasing fine code should shorten
the period. Both draws cover the same endpoints. Averaging their periods
by code hides the second draw's reversal.

    >>> from itertools import pairwise
    >>> def fine_steps_pass(periods_ps):
    ...     return all(0 <= a - b <= 20 for a, b in pairwise(periods_ps))
    >>> draws = [(5020, 5005, 4990, 4985), (5020, 5000, 5001, 4985)]
    >>> fine_steps_pass([sum(pair) / len(pair) for pair in zip(*draws)])
    True
    >>> [fine_steps_pass(draw) for draw in draws]
    [True, False]

**R7, dead zone.** Start at 200 MHz with zero detector output. In a draw
whose dead zone covers the entire input phase range, the loop holds its code
through a persistent +5 % DCO step. That draw fails acquisition even though
its output periods have zero standard deviation.

    >>> from fractions import Fraction
    >>> from verification.test_lock_measurement import clock_edges, lock_time_ns
    >>> from statistics import stdev
    >>> stuck_edges = clock_edges(period_ns=Fraction(100, 21))
    >>> stdev(b - a for a, b in pairwise(stuck_edges))
    0.0
    >>> lock_time_ns(stuck_edges, reference_period_ns=20, divider=4) is None
    True

**R4, temperature near the limit.** Suppose the DCO and detector consume
1,200 µW at 27 °C and the digital estimate at 25 °C is 790 µW. The digital
term below requires characterization or a justified upper bound at 27 °C.
Try missing evidence, a bound exactly at the budget and a bound above it.

    >>> def r4_grade(digital_27c_uw):
    ...     if digital_27c_uw is None:
    ...         return "ungraded"
    ...     return "pass" if 1200 + digital_27c_uw <= 2000 else "fail"
    >>> [r4_grade(bound) for bound in (None, 800, 810)]
    ['ungraded', 'pass', 'fail']
