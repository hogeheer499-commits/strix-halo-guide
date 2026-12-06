"""Additional grading cases that are kept out of the model prompt."""

import random
import unittest

from windows import merge_windows


class HeldOutWindowsTest(unittest.TestCase):
    def test_empty_one_shot_iterables(self):
        class EmptyWindows:
            def __init__(self):
                self.calls = 0

            def __iter__(self):
                self.calls += 1
                if self.calls != 1:
                    raise AssertionError("an empty iterable must also support a single pass")
                return iter(())

        for windows in (iter([]), (window for window in ()), EmptyWindows()):
            with self.subTest(iterable=type(windows).__name__):
                self.assertEqual(merge_windows(windows, gap=2), [])

    def test_long_chain_crosses_negative_values(self):
        windows = [(19, 20), (10, 11), (-5, -2), (7, 7), (0, 5), (21, 21), (3, 5)]
        self.assertEqual(merge_windows(windows, 2), [(-5, 7), (10, 11), (19, 21)])

    def test_random_sets_against_connected_components(self):
        rng = random.Random(619)
        for _ in range(32):
            gap = rng.randrange(5)
            starts = rng.sample(range(-24, 50), rng.randrange(1, 21))
            original = [(start, start + rng.randrange(8)) for start in starts]
            groups = [{window} for window in original]
            for a in original:
                for b in original:
                    if max(a[0], b[0]) - min(a[1], b[1]) <= gap:
                        left = next(group for group in groups if a in group)
                        right = next(group for group in groups if b in group)
                        if left is not right:
                            left.update(right)
                            groups.remove(right)
            expected = sorted((min(a for a, _ in group), max(b for _, b in group)) for group in groups)
            self.assertEqual(merge_windows(iter(original), gap), expected)

    def test_reversed_intervals_inside_an_existing_group(self):
        cases = ([(1, 10), (5, 4)], [(5, 4), (1, 10)], [(-9, -1), (-4, -5)],
                 [(1, 3), (5, 4)], [(3, 10), (3, 2)], [(4, 4), (5, 4)])
        for windows in cases:
            with self.subTest(windows=windows), self.assertRaises(ValueError):
                merge_windows(iter(windows), gap=2)

    def test_reversed_intervals_with_a_zero_endpoint(self):
        cases = ([(3, 0)], [(0, -1)], [(-5, 5), (0, -2)], [(4, 0), (0, 0), (3, 6)])
        for windows in cases:
            with self.subTest(windows=windows), self.assertRaises(ValueError):
                merge_windows(iter(windows), gap=2)

    def test_single_use_iterable_duplicates_and_large_values(self):
        class Windows:
            calls = 0

            def __iter__(self):
                self.calls += 1
                if self.calls != 1:
                    raise AssertionError("windows must support a single pass")
                return iter([(2**60, 2**60), (-10, -5), (-10, -5), (-5, -4)])

        self.assertEqual(merge_windows(Windows()), [(-10, -4), (2**60, 2**60)])
