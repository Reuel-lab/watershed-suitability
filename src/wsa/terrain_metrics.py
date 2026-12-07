"""Slope and hillshade from the DEM."""

from __future__ import annotations

import numpy as np


def slope_degrees(dem: np.ndarray, cell: float) -> np.ndarray:
    dz_dy, dz_dx = np.gradient(dem, cell)
    return np.degrees(np.arctan(np.hypot(dz_dx, dz_dy)))


def hillshade(dem: np.ndarray, cell: float, azimuth: float = 315, altitude: float = 45) -> np.ndarray:
    dz_dy, dz_dx = np.gradient(dem, cell)
    slope = np.arctan(np.hypot(dz_dx, dz_dy))
    aspect = np.arctan2(-dz_dx, dz_dy)
    az = np.radians(360 - azimuth + 90)
    alt = np.radians(altitude)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    return np.clip(shade, 0, 1)
