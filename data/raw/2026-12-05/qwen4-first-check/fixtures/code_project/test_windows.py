import unittest

from windows import merge_windows


class MergeWindowsTest(unittest.TestCase):
    def test_empty_and_disjoint(self):
        self.assertEqual(merge_windows([]), [])
        self.assertEqual(merge_windows([(7, 9), (1, 3)]), [(1, 3), (7, 9)])

    def test_transitive_overlap_and_nested_window(self):
        windows = [(8, 12), (1, 5), (3, 4), (5, 9), (19, 20)]
        self.assertEqual(merge_windows(windows), [(1, 12), (19, 20)])

    def test_gap_inclusive_and_nonmutating(self):
        windows = [(8, 10), (1, 3), (5, 6), (14, 15)]
        original = windows[:]
        self.assertEqual(merge_windows(windows, gap=2), [(1, 10), (14, 15)])
        self.assertEqual(windows, original)

    def test_equal_start_and_touching_windows(self):
        self.assertEqual(merge_windows([(8, 10), (2, 8), (2, 4)]), [(2, 10)])

    def test_boundary_and_zero_width(self):
        self.assertEqual(merge_windows(iter([(-4, -4), (-3, 0), (0, 0)])),
                         [(-4, -4), (-3, 0)])

    def test_bad_window_and_gap(self):
        with self.assertRaises(ValueError):
            merge_windows([(6, 1)])
        with self.assertRaises(ValueError):
            merge_windows([], gap=-1)
