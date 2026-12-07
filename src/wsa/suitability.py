"""Multi-criteria site suitability: AHP weights, fuzzy scores and constraints."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import ndimage

from . import config

# Saaty's random consistency index for matrices of size n.
RANDOM_INDEX = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32}


def ahp_weights(matrix) -> tuple[np.ndarray, float]:
    """Criterion weights from a pairwise comparison matrix, plus its consistency ratio.

    Weights are the normalised principal eigenvector. A consistency ratio below
    0.10 means the comparisons are acceptably consistent.
    """
    a = np.asarray(matrix, dtype=float)
    values, vectors = np.linalg.eig(a)
    k = np.argmax(values.real)
    w = np.abs(vectors[:, k].real)
    w = w / w.sum()
    n = a.shape[0]
    ci = (values[k].real - n) / (n - 1) if n > 2 else 0.0
    cr = ci / RANDOM_INDEX[n] if RANDOM_INDEX.get(n) else 0.0
    return w, float(cr)


def decreasing(x: np.ndarray, best: float, worst: float) -> np.ndarray:
    """1 at or below `best`, 0 at or above `worst`, linear between."""
    return np.clip((worst - x) / (worst - best), 0, 1)


def trapezoid(x: np.ndarray, zero: tuple[float, float], ideal: tuple[float, float]) -> np.ndarray:
    """0 outside `zero`, 1 inside `ideal`, linear on each side."""
    rising = np.clip((x - zero[0]) / (ideal[0] - zero[0]), 0, 1)
    falling = np.clip((zero[1] - x) / (zero[1] - ideal[1]), 0, 1)
    return np.minimum(rising, falling)


def criterion_scores(slope, distance_m, hand) -> dict[str, np.ndarray]:
    return {
        "slope": decreasing(slope, config.SLOPE_BEST_DEG, config.SLOPE_WORST_DEG),
        "distance_to_stream": decreasing(distance_m, config.DISTANCE_BEST_M, config.DISTANCE_WORST_M),
        "height_above_drainage": trapezoid(np.nan_to_num(hand, nan=999), config.HAND_ZERO_M, config.HAND_IDEAL_M),
    }


def constraints(slope, distance_m, hand, study_area) -> np.ndarray:
    """True where development is allowed."""
    return (
        study_area
        & (slope <= config.MAX_SLOPE_DEG)
        & (distance_m > config.RIPARIAN_BUFFER_M)
        & (np.nan_to_num(hand, nan=0) >= config.MIN_HAND_M)
    )


def weighted_overlay(scores: dict[str, np.ndarray], weights, allowed: np.ndarray) -> np.ndarray:
    total = sum(w * scores[name] for name, w in zip(config.CRITERIA, weights))
    return np.where(allowed, total, 0.0)


def candidate_sites(score: np.ndarray) -> tuple[np.ndarray, pd.DataFrame]:
    """Label connected high-suitability areas and rank those big enough to use."""
    high = score >= config.HIGH_SUITABILITY
    labels, n = ndimage.label(high, structure=np.ones((3, 3)))
    rows = []
    for lab in range(1, n + 1):
        cells = labels == lab
        area = cells.sum() * config.CELL_AREA_HA
        if area < config.MIN_SITE_HA:
            labels[cells] = 0
            continue
        # Label point: the cell deepest inside the site, so it never falls outside
        # an irregular shape the way a centroid can.
        inner = ndimage.distance_transform_edt(cells)
        r, c = np.unravel_index(np.argmax(inner), cells.shape)
        rows.append(
            {
                "label": lab,
                "area_ha": round(float(area), 1),
                "mean_score": round(float(score[cells].mean()), 3),
                "label_row": int(r),
                "label_col": int(c),
            }
        )
    table = pd.DataFrame(rows)
    if table.empty:
        return labels, table
    table = table.sort_values(["mean_score", "area_ha"], ascending=False).reset_index(drop=True)
    table.insert(0, "site", [f"S{i + 1}" for i in range(len(table))])
    return labels, table
