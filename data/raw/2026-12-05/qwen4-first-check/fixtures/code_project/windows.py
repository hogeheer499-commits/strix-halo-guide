"""Combine maintenance windows for one service."""


def merge_windows(windows, gap=0):
    """Return maintenance windows in ascending order."""
    return sorted(windows)
