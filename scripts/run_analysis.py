"""Run the watershed delineation and site suitability analysis.

Usage:
    python scripts/run_analysis.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from wsa import config, hydrology, plots, suitability  # noqa: E402
from wsa.terrain import simulate_dem  # noqa: E402
from wsa.terrain_metrics import hillshade, slope_degrees  # noqa: E402

REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    cell_km2 = config.CELL_M**2 / 1e6

    raw = simulate_dem()
    dem = hydrology.fill_sinks(raw)
    filled_cells = int((dem - raw > 0.01).sum())

    direction = hydrology.d8_direction(dem)
    downstream = hydrology.downstream_index(direction)
    acc = hydrology.flow_accumulation(dem, downstream)
    streams = acc * cell_km2 >= config.STREAM_THRESHOLD_KM2

    # Main outlet: the edge cell with the most drainage.
    edge = np.zeros(dem.shape, bool)
    edge[[0, -1], :] = True
    edge[:, [0, -1]] = True
    outlet = np.unravel_index(np.argmax(np.where(edge, acc, 0)), dem.shape)
    basin = hydrology.watershed(downstream, dem.shape, outlet)

    # A proposed river intake on the main channel, about 40% of the way down.
    target = 0.4 * acc[outlet]
    channel = streams & basin & (np.abs(np.arange(config.ROWS)[:, None] - int(config.ROWS * 0.45)) < 30)
    pour = np.unravel_index(np.argmin(np.where(channel, np.abs(acc - target), np.inf)), dem.shape)
    sub_basin = hydrology.watershed(downstream, dem.shape, pour)

    slope = slope_degrees(raw, config.CELL_M)
    distance = ndimage.distance_transform_edt(~streams) * config.CELL_M
    hand = hydrology.height_above_drainage(dem, downstream, streams)

    weights, cr = suitability.ahp_weights(config.AHP_MATRIX)
    scores = suitability.criterion_scores(slope, distance, hand)
    allowed = suitability.constraints(slope, distance, hand, basin)
    score = suitability.weighted_overlay(scores, weights, allowed)
    labels, sites = suitability.candidate_sites(score)

    # Tables
    hydro = pd.DataFrame(
        [
            ("Study area", config.ROWS * config.COLS * cell_km2, "km²"),
            ("Main watershed", basin.sum() * cell_km2, "km²"),
            ("Sub-catchment above intake", sub_basin.sum() * cell_km2, "km²"),
            ("Stream length", streams.sum() * config.CELL_M / 1000, "km (cell-count estimate)"),
            ("Drainage density", (streams & basin).sum() * config.CELL_M / 1000 / (basin.sum() * cell_km2), "km per km²"),
            ("Cells raised by sink filling", filled_cells, "cells"),
            ("Relief within the watershed", raw[basin].max() - raw[basin].min(), "m"),
        ],
        columns=["measure", "value", "unit"],
    )
    hydro["value"] = hydro["value"].round(2)
    hydro.to_csv(REPORTS / "hydrology_summary.csv", index=False)

    ahp = pd.DataFrame({"criterion": config.CRITERIA, "weight": weights.round(3)})
    ahp.to_csv(REPORTS / "ahp_weights.csv", index=False)

    bins = [-0.01, 0.0001, 0.5, config.HIGH_SUITABILITY, 1.0]
    names = ["Excluded", "Low (<0.50)", f"Moderate (0.50–{config.HIGH_SUITABILITY:.2f})", f"High (≥{config.HIGH_SUITABILITY:.2f})"]
    classes = pd.cut(score[basin], bins=bins, labels=names, include_lowest=True)
    area = classes.value_counts().reindex(names) * config.CELL_AREA_HA
    area_table = pd.DataFrame({"area_ha": area.round(1), "share_pct": (area / area.sum() * 100).round(1)})
    area_table.to_csv(REPORTS / "suitability_classes_ha.csv", index_label="class")

    excluded = {
        "Slope above 15°": (slope > config.MAX_SLOPE_DEG) & basin,
        f"Within {config.RIPARIAN_BUFFER_M:.0f} m of a stream": (distance <= config.RIPARIAN_BUFFER_M) & basin,
        f"Less than {config.MIN_HAND_M} m above drainage": (np.nan_to_num(hand) < config.MIN_HAND_M) & basin,
    }
    pd.DataFrame(
        {"constraint": list(excluded), "area_ha": [round(m.sum() * config.CELL_AREA_HA, 1) for m in excluded.values()]}
    ).to_csv(REPORTS / "constraint_areas_ha.csv", index=False)

    sites.drop(columns="label").to_csv(REPORTS / "candidate_sites.csv", index=False)

    # Sensitivity: raise each weight by 20% in turn, renormalise, and check
    # how the high-suitability area and the best site respond.
    sens = []
    base_high = (score >= config.HIGH_SUITABILITY).sum() * config.CELL_AREA_HA
    top_label = sites.iloc[0]["label"] if not sites.empty else None
    for i, name in enumerate(config.CRITERIA):
        for factor in (0.8, 1.2):
            w = weights.copy()
            w[i] *= factor
            w /= w.sum()
            s = suitability.weighted_overlay(scores, w, allowed)
            high = (s >= config.HIGH_SUITABILITY).sum() * config.CELL_AREA_HA
            top_kept = bool(top_label is not None and (s[labels == top_label] >= config.HIGH_SUITABILITY).mean() > 0.5)
            sens.append({"criterion": name, "weight_change": f"{(factor - 1) * 100:+.0f}%",
                         "high_area_ha": round(high, 1), "change_vs_base_pct": round((high / base_high - 1) * 100, 1),
                         "best_site_still_high": top_kept})
    sens_table = pd.DataFrame(sens)
    sens_table.to_csv(REPORTS / "weight_sensitivity.csv", index=False)

    # Figures
    shade = hillshade(raw, config.CELL_M)
    plots.plot_hydrology(raw, shade, streams, basin, sub_basin, outlet, pour, FIGURES / "01_streams_watersheds.png")
    plots.plot_terrain_inputs(slope, distance, hand, FIGURES / "02_terrain_inputs.png")
    plots.plot_criteria(scores, FIGURES / "03_criterion_scores.png")
    plots.plot_suitability(score, allowed, basin, shade, labels, sites, FIGURES / "04_suitability.png")

    lines = ["# Results summary (simulated 8 × 8 km area)", "", hydro.to_markdown(index=False), "",
             f"AHP weights (consistency ratio {cr:.3f}):", "", ahp.to_markdown(index=False), "",
             area_table.to_markdown(), "", sites.drop(columns="label").to_markdown(index=False), "",
             sens_table.to_markdown(index=False)]
    (REPORTS / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
