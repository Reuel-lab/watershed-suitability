"""Figures for the report and README."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from . import config

plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
                     "figure.dpi": 110, "savefig.bbox": "tight"})

EXTENT_KM = [0, config.COLS * config.CELL_M / 1000, 0, config.ROWS * config.CELL_M / 1000]


def _axes(ax):
    ax.set_xlabel("km")
    ax.set_ylabel("km")


def _show(ax, data, **kw):
    return ax.imshow(data, extent=EXTENT_KM, origin="upper", **kw)


def plot_hydrology(dem, shade, streams, basin, sub_basin, outlet, pour, path):
    fig, ax = plt.subplots(figsize=(7.2, 6.6))
    _show(ax, dem, cmap="terrain", alpha=0.85)
    _show(ax, shade, cmap="gray", alpha=0.35)
    _show(ax, np.ma.masked_where(~streams, streams), cmap=ListedColormap(["#2b6cb0"]), interpolation="nearest")
    for mask, colour, label in ((basin, "#1a202c", "Main watershed"), (sub_basin, "#c53030", "Sub-catchment above intake")):
        ax.contour(mask.astype(float), levels=[0.5], colors=colour, linewidths=1.6,
                   extent=EXTENT_KM, origin="upper")
    to_km = lambda rc: ((rc[1] + 0.5) * config.CELL_M / 1000, (config.ROWS - rc[0] - 0.5) * config.CELL_M / 1000)
    ax.plot(*to_km(outlet), "o", color="#1a202c", ms=7)
    ax.plot(*to_km(pour), "^", color="#c53030", ms=8)
    ax.legend(handles=[Patch(color="#2b6cb0", label=f"Streams (> {config.STREAM_THRESHOLD_KM2} km² drainage)"),
                       Patch(facecolor="none", edgecolor="#1a202c", label="Main watershed and outlet (●)"),
                       Patch(facecolor="none", edgecolor="#c53030", label="Sub-catchment above intake (▲)")],
              loc="upper right", fontsize=8, framealpha=0.9)
    ax.set_title("Streams and watersheds on the simulated DEM")
    _axes(ax)
    fig.savefig(path)
    plt.close(fig)


def plot_terrain_inputs(slope, distance, hand, path):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.4))
    items = ((slope, "Slope (degrees)", "magma_r", 0, 20),
             (distance, "Distance to stream (m)", "viridis", 0, 2000),
             (np.nan_to_num(hand), "Height above nearest drainage (m)", "cividis", 0, 150))
    for ax, (data, title, cmap, lo, hi) in zip(axes, items):
        im = _show(ax, data, cmap=cmap, vmin=lo, vmax=hi)
        ax.set_title(title)
        _axes(ax)
        fig.colorbar(im, ax=ax, shrink=0.8)
    fig.savefig(path)
    plt.close(fig)


def plot_criteria(scores, path):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.4))
    titles = {"slope": "Slope score", "distance_to_stream": "Distance score",
              "height_above_drainage": "Flood safety and pumping score"}
    for ax, name in zip(axes, config.CRITERIA):
        im = _show(ax, scores[name], cmap="YlGn", vmin=0, vmax=1)
        ax.set_title(titles[name])
        _axes(ax)
    fig.colorbar(im, ax=axes, shrink=0.8, label="Score (1 = most suitable)")
    fig.savefig(path)
    plt.close(fig)


def plot_suitability(score, allowed, basin, shade, labels, sites, path):
    fig, ax = plt.subplots(figsize=(7.4, 6.6))
    _show(ax, shade, cmap="gray", alpha=0.25)
    shown = np.ma.masked_where(~allowed, score)
    im = _show(ax, shown, cmap="RdYlGn", vmin=0, vmax=1, alpha=0.9)
    _show(ax, np.ma.masked_where(allowed | ~basin, basin), cmap=ListedColormap(["#4a5568"]), alpha=0.85,
          interpolation="nearest")
    ax.contour(basin.astype(float), levels=[0.5], colors="#1a202c", linewidths=1.2, extent=EXTENT_KM, origin="upper")
    ax.contour((labels > 0).astype(float), levels=[0.5], colors="#1a202c", linewidths=1.0,
               extent=EXTENT_KM, origin="upper")
    for _, s in sites.head(5).iterrows():
        x = (s.label_col + 0.5) * config.CELL_M / 1000
        y = (config.ROWS - s.label_row - 0.5) * config.CELL_M / 1000
        ax.annotate(s.site, (x, y), fontsize=9, fontweight="bold", ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#1a202c", lw=0.8))
    fig.colorbar(im, ax=ax, shrink=0.8, label="Suitability score")
    ax.legend(handles=[Patch(color="#4a5568", label="Excluded by a constraint"),
                       Patch(facecolor="none", edgecolor="#1a202c", label="Watershed and site outlines")],
              loc="lower right", fontsize=8, framealpha=0.95)
    ax.set_title("Irrigation scheme suitability, top five candidate sites")
    _axes(ax)
    fig.savefig(path)
    plt.close(fig)
