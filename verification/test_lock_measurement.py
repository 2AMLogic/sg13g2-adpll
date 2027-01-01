"""Synthetic acquisition and phase tracking traces for spec/target-spec.md."""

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


def tracks_phase(reference_edges_ns, feedback_edges_ns, target_period_ns):
    """Check phase excursion across consecutive, already aligned edge pairs."""
    if len(reference_edges_ns) < 2 or len(reference_edges_ns) != len(feedback_edges_ns):
        return False
    error_ns = [
        feedback_ns - reference_ns
        for reference_ns, feedback_ns in zip(reference_edges_ns, feedback_edges_ns)
    ]
    return max(error_ns) - min(error_ns) <= target_period_ns


class LockMeasurementTests(TestCase):
    def test_nominal_clock_locks_at_first_window_end(self):
        self.assertEqual(lock_time_ns(clock_edges(), 20, 4), 1_000)

    def test_startup_delay_can_fail_despite_identical_steady_periods(self):
        self.assertEqual(lock_time_ns(clock_edges(), 20, 4), 1_000)
        delayed_edges = clock_edges(first_ns=20_500)
        self.assertEqual(lock_time_ns(delayed_edges, 20, 4), 21_500)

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


class PhaseTrackingTests(TestCase):
    def test_bounded_phase_tracks_across_a_reference_cycle_boundary(self):
        reference = clock_edges(period_ns=20, through_ns=50_000)
        # A constant offset near a cycle boundary with bounded timing variation.
        feedback = [
            edge + Fraction(199 + 2 * (index % 2), 10)
            for index, edge in enumerate(reference)
        ]
        self.assertTrue(tracks_phase(reference, feedback, 5))

    def test_steady_frequency_inside_both_bands_can_fail_phase_tracking(self):
        divider = 4
        reference_period = 20
        reference = clock_edges(period_ns=reference_period, through_ns=50_000)
        for frequency_ratio in (Fraction(2001, 2000), Fraction(1999, 2000)):
            with self.subTest(frequency_ratio=frequency_ratio):
                output_period = Fraction(5) / frequency_ratio
                last_edge = (len(reference) - 1) * divider * output_period
                output = clock_edges(period_ns=output_period, through_ns=last_edge)
                feedback = output[::divider]
                measured_ratio = (len(output) - 1) * 5 / (output[-1] - output[0])
                self.assertLessEqual(abs(measured_ratio - 1), Fraction(1, 1000))
                self.assertEqual(lock_time_ns(output, reference_period, divider), 1_000)
                self.assertFalse(tracks_phase(reference, feedback, 5))

    def test_phase_excursion_fails_even_if_phase_returns_to_start(self):
        reference = [0, 20, 40, 60, 80, 100]
        feedback = [0, 20, 60, 70, 80, 100]
        self.assertFalse(tracks_phase(reference, feedback, 5))

    def test_missing_feedback_edge_fails(self):
        self.assertFalse(tracks_phase([0, 20, 40], [0, 20], 5))
