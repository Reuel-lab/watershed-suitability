"""Simulated digital elevation model (DEM).

A valley falls from north to south, with ridges on either side, a few
hills and smooth random relief. No real place is represented.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from . import config


def simulate_dem(seed: int = config.SEED) -> np.ndarray:
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0 : config.ROWS, 0 : config.COLS].astype(float)
    y = yy / config.ROWS
    x = xx / config.COLS

    regional = 1700 - 320 * y  # falls 320 m from north to south
    meander = 0.5 + 0.12 * np.sin(3.2 * y * np.pi)
    valley = 140 * (np.abs(x - meander) / 0.5) ** 1.4  # ridges either side

    hills = np.zeros_like(x)
    for _ in range(9):
        cy, cx = rng.uniform(0.1, 0.9, size=2)
        r = rng.uniform(0.04, 0.10)
        h = rng.uniform(10, 30)
        hills += h * np.exp(-(((y - cy) ** 2 + (x - cx) ** 2) / (2 * r**2)))

    relief = ndimage.gaussian_filter(rng.normal(size=x.shape), sigma=12)
    relief = 10 * relief / relief.std()

    dem = regional + valley + hills + relief
    # Add a few closed depressions, as real DEMs have, so sink filling matters.
    for _ in range(25):
        r, c = rng.integers(10, config.ROWS - 10, size=2)
        dem[r - 1 : r + 2, c - 1 : c + 2] -= rng.uniform(1, 4)
    return dem.astype(np.float64)
