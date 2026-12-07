"""Sink filling, D8 flow routing, flow accumulation, streams and watersheds."""

from __future__ import annotations

import heapq

import numpy as np

# D8 neighbour offsets, clockwise from east, and their distances in cells.
OFFSETS = np.array(
    [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)]
)
DISTANCES = np.hypot(OFFSETS[:, 0], OFFSETS[:, 1])


def fill_sinks(dem: np.ndarray, epsilon: float = 1e-4) -> np.ndarray:
    """Priority-flood sink filling (Barnes et al. 2014, with epsilon).

    Floods the DEM inwards from its edges, raising each cell to just above the
    lowest path to the edge. Every cell then drains off the map, and flats get
    a tiny gradient so flow directions are always defined.
    """
    rows, cols = dem.shape
    filled = dem.copy()
    done = np.zeros(dem.shape, bool)
    heap: list[tuple[float, int, int]] = []
    for r in range(rows):
        for c in (0, cols - 1):
            heapq.heappush(heap, (filled[r, c], r, c))
            done[r, c] = True
    for c in range(1, cols - 1):
        for r in (0, rows - 1):
            heapq.heappush(heap, (filled[r, c], r, c))
            done[r, c] = True

    while heap:
        z, r, c = heapq.heappop(heap)
        for dr, dc in OFFSETS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and not done[nr, nc]:
                done[nr, nc] = True
                if filled[nr, nc] <= z:
                    filled[nr, nc] = z + epsilon
                heapq.heappush(heap, (filled[nr, nc], nr, nc))
    return filled


def d8_direction(dem: np.ndarray) -> np.ndarray:
    """Index (0-7) of the steepest downhill neighbour, or -1 where none exists."""
    rows, cols = dem.shape
    padded = np.pad(dem, 1, mode="constant", constant_values=np.inf)
    drops = np.empty((8, rows, cols))
    for k, (dr, dc) in enumerate(OFFSETS):
        neighbour = padded[1 + dr : 1 + dr + rows, 1 + dc : 1 + dc + cols]
        drops[k] = (dem - neighbour) / DISTANCES[k]
    direction = drops.argmax(axis=0)
    direction[drops.max(axis=0) <= 0] = -1
    return direction


def downstream_index(direction: np.ndarray) -> np.ndarray:
    """Flat index of each cell's downstream neighbour, or -1 at outlets."""
    rows, cols = direction.shape
    rr, cc = np.mgrid[0:rows, 0:cols]
    safe = np.where(direction >= 0, direction, 0)
    nr = rr + OFFSETS[safe, 0]
    nc = cc + OFFSETS[safe, 1]
    inside = (direction >= 0) & (nr >= 0) & (nr < rows) & (nc >= 0) & (nc < cols)
    out = np.where(inside, nr * cols + nc, -1)
    return out.ravel()


def flow_accumulation(dem: np.ndarray, downstream: np.ndarray) -> np.ndarray:
    """Number of cells draining through each cell, including itself."""
    order = np.argsort(dem.ravel())[::-1]  # highest first
    acc = np.ones(dem.size)
    for i in order:
        d = downstream[i]
        if d >= 0:
            acc[d] += acc[i]
    return acc.reshape(dem.shape)


def watershed(downstream: np.ndarray, shape: tuple[int, int], outlet: tuple[int, int]) -> np.ndarray:
    """Boolean mask of every cell that drains through the outlet cell."""
    n = downstream.size
    upstream: list[list[int]] = [[] for _ in range(n)]
    for i, d in enumerate(downstream):
        if d >= 0:
            upstream[d].append(i)
    mask = np.zeros(n, bool)
    stack = [outlet[0] * shape[1] + outlet[1]]
    while stack:
        i = stack.pop()
        if not mask[i]:
            mask[i] = True
            stack.extend(upstream[i])
    return mask.reshape(shape)


def height_above_drainage(dem: np.ndarray, downstream: np.ndarray, streams: np.ndarray) -> np.ndarray:
    """Height Above Nearest Drainage (HAND), in metres.

    For each cell, the drop to the stream cell its flow path first reaches.
    Cells are processed from lowest to highest, so each cell's downstream
    neighbour is already resolved.
    """
    flat_dem = dem.ravel()
    flat_streams = streams.ravel()
    stream_z = np.full(dem.size, np.nan)
    for i in np.argsort(flat_dem):
        if flat_streams[i]:
            stream_z[i] = flat_dem[i]
        elif downstream[i] >= 0:
            stream_z[i] = stream_z[downstream[i]]
    hand = flat_dem - stream_z
    return hand.reshape(dem.shape)
