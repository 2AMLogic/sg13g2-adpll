"""Synthetic regression traces for the R2 grading rule in spec/target-spec.md."""

from bisect import bisect_left, bisect_right
from fractions import Fraction
from unittest import TestCase


def lock_time_ns(edges_ns, reference_period_ns, divider, observation_end_ns=40_000):
    """Return the first sustained passing window end after an event at t = 0."""
    window_ns = 1_000
    target_period_ns = Fraction(reference_period_ns) / divider
    edge_margin_ns = 2 * target_period_ns
    frequency_tolerance = Fraction(1, 200)

    last_tick = (observation_end_ns - window_ns) // reference_period_ns
    window_ends = [
        window_ns + tick * reference_period_ns for tick in range(last_tick + 1)
    ]
    if window_ends[-1] < observation_end_ns:
        window_ends.append(observation_end_ns)

    lock_time = None
    for end_ns in window_ends:
        start_ns = end_ns - window_ns
        first = bisect_left(edges_ns, start_ns)
        end = bisect_right(edges_ns, end_ns)
        if (
            end - first < 2
            or edges_ns[first] - start_ns > edge_margin_ns
            or end_ns - edges_ns[end - 1] > edge_margin_ns
        ):
            lock_time = None
            continue
        elapsed_ns = edges_ns[end - 1] - edges_ns[first]
        frequency_ratio = (end - first - 1) * target_period_ns / elapsed_ns
        if abs(frequency_ratio - 1) > frequency_tolerance:
            lock_time = None
        elif lock_time is None:
            lock_time = end_ns
    return lock_time


def clock_edges(period_ns=5, first_ns=0, through_ns=40_000):
    return [
        first_ns + cycle * period_ns
        for cycle in range((through_ns - first_ns) // period_ns + 1)
    ]


class LockMeasurementTests(TestCase):
    def test_nominal_clock_locks_at_first_window_end(self):
        self.assertEqual(lock_time_ns(clock_edges(), 20, 4), 1_000)

    def test_first_edge_after_deadline_cannot_pass(self):
        edges = clock_edges(first_ns=20_500)
        self.assertEqual(lock_time_ns(edges, 20, 4), 21_500)

    def test_valid_window_ending_on_deadline_qualifies(self):
        edges = clock_edges(first_ns=19_000)
        self.assertEqual(lock_time_ns(edges, 20, 4), 20_000)

    def test_frequency_band_uses_the_applied_reference_frequency(self):
        reference_period = Fraction(20) / Fraction(10_001, 10_000)
        target_period = reference_period / 4
        edges = clock_edges(period_ns=target_period / Fraction(201, 200))
        self.assertEqual(lock_time_ns(edges, reference_period, 4), 1_000)

    def test_fixed_code_fails_under_either_persistent_step(self):
        for scale in (Fraction(105, 100), Fraction(95, 100)):
            with self.subTest(scale=scale):
                edges = clock_edges(period_ns=5 / scale)
                self.assertIsNone(lock_time_ns(edges, 20, 4))

    def test_clock_can_reacquire_while_step_is_active(self):
        shifted = clock_edges(period_ns=Fraction(100, 21), through_ns=10_000)
        corrected = clock_edges(first_ns=10_000)
        self.assertEqual(lock_time_ns(shifted[:-1] + corrected, 20, 4), 10_900)

    def test_clock_must_last_through_observation_between_window_ticks(self):
        self.assertIsNone(lock_time_ns(clock_edges(), 20, 4, observation_end_ns=40_011))
