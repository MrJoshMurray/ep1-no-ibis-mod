"""Check a simple E-P1 RGB cube interpolation against held-out patches."""

import argparse
import json
from pathlib import Path

import numpy as np


def interpolate(levels, cube, points):
    """Interpolate inside a regular raw-RGB cube without extrapolating."""
    levels, points = np.asarray(levels), np.asarray(points)
    if (levels.ndim != 1 or len(levels) < 2 or np.any(np.diff(levels) <= 0)
            or cube.shape != (len(levels), len(levels), len(levels), 3)
            or points.ndim != 2 or points.shape[1] != 3):
        raise ValueError("invalid cube or points")
    if (points < levels[0]).any() or (points > levels[-1]).any():
        raise ValueError("cannot extrapolate outside the measured cube")
    high = np.searchsorted(levels, points, side="right").clip(1, len(levels) - 1)
    low = high - 1
    fraction = (points - levels[low]) / (levels[high] - levels[low])
    prediction = np.zeros((len(points), 3), dtype=float)
    for r in (0, 1):
        for g in (0, 1):
            for b in (0, 1):
                choices = (r, g, b)
                index = [high[:, i] if choice else low[:, i]
                         for i, choice in enumerate(choices)]
                weights = [fraction[:, i] if choice else 1 - fraction[:, i]
                           for i, choice in enumerate(choices)]
                prediction += (weights[0] * weights[1] * weights[2])[:, None] * cube[tuple(index)]
    return prediction


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("readings", type=Path)
    args = parser.parse_args()
    with np.load(args.readings, allow_pickle=False) as data:
        raw, jpg, kind, good = (data[key] for key in ("raw_rgb", "jpg", "kind", "good"))
    levels = np.array([0, 30, 75, 150, 300, 600, 1200])
    cube = np.empty((len(levels), len(levels), len(levels), 3))
    for i, red in enumerate(levels):
        for j, green in enumerate(levels):
            for k, blue in enumerate(levels):
                selected = (kind == 2) & good & (raw == [red, green, blue]).all(axis=1)
                if not selected.any():
                    raise ValueError("a color-cube cell has no valid measurement")
                cube[i, j, k] = np.median(jpg[selected], axis=0)
    heldout = (kind == 4) & good
    inside = heldout & (raw >= levels[0]).all(axis=1) & (raw <= levels[-1]).all(axis=1)
    if not inside.any():
        raise ValueError("no held-out patches within the cube")
    error = np.abs(interpolate(levels, cube, raw[inside]) - jpg[inside])
    print(json.dumps({
        "held_out_inside_cube": int(inside.sum()),
        "held_out_outside_cube": int(heldout.sum() - inside.sum()),
        "absolute_rgb_code_error_mean": float(error.mean()),
        "absolute_rgb_code_error_median": float(np.median(error)),
        "absolute_rgb_code_error_p95": float(np.percentile(error, 95)),
        "absolute_rgb_code_error_max": float(error.max()),
        "method": "trilinear interpolation of measured Natural JPEG cube; not a camera pipeline model",
    }, indent=2))


if __name__ == "__main__":
    main()
