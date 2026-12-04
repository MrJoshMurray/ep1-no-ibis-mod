"""Sample median RGB and within-window spread at image coordinates."""

import numpy as np


def sample_windows(jpg, xy, half):
    """Return median RGB and maximum channel standard deviation per window."""
    if jpg.ndim != 3 or jpg.shape[2] != 3 or half < 1:
        raise ValueError("expected an RGB image and a positive window half-size")
    xy = np.asarray(xy)
    if xy.ndim != 2 or xy.shape[1] != 2 or not np.isfinite(xy).all():
        raise ValueError("expected finite x,y coordinates")
    height, width = jpg.shape[:2]
    med = np.full((len(xy), 3), np.nan)
    spread = np.full(len(xy), np.nan)
    for i, (x, y) in enumerate(np.round(xy).astype(int)):
        if x - half < 0 or y - half < 0 or x + half > width or y + half > height:
            continue
        window = jpg[y - half : y + half, x - half : x + half].reshape(-1, 3).astype(float)
        med[i] = np.median(window, 0)
        spread[i] = window.std(0).max()
    return med, spread
