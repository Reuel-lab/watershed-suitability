import numpy as np

from wsa import hydrology


def _plane(rows=20, cols=15):
    """A plane sloping down towards the south (increasing row index)."""
    yy, xx = np.mgrid[0:rows, 0:cols]
    return 100.0 - yy * 1.0 + 0.01 * np.abs(xx - cols // 2)


def test_fill_removes_interior_pits():
    dem = _plane()
    dem[8, 7] -= 5  # a pit
    filled = hydrology.fill_sinks(dem)
    direction = hydrology.d8_direction(filled)
    interior = direction[1:-1, 1:-1]
    assert (interior >= 0).all()  # every interior cell now drains somewhere
    assert (filled >= dem).all()  # filling only raises cells


def test_flow_on_a_plane_goes_downhill():
    dem = _plane()
    direction = hydrology.d8_direction(dem)
    # Away from the centre line, flow moves south or diagonally south.
    assert set(np.unique(direction[2:-2, 2:-2])) <= {1, 2, 3}


def test_accumulation_conserves_cells():
    dem = hydrology.fill_sinks(_plane())
    downstream = hydrology.downstream_index(hydrology.d8_direction(dem))
    acc = hydrology.flow_accumulation(dem, downstream)
    outlets = downstream == -1
    assert np.isclose(acc.ravel()[outlets].sum(), dem.size)


def test_watershed_matches_accumulation_at_outlet():
    dem = hydrology.fill_sinks(_plane())
    downstream = hydrology.downstream_index(hydrology.d8_direction(dem))
    acc = hydrology.flow_accumulation(dem, downstream)
    outlet = np.unravel_index(np.argmax(acc), dem.shape)
    basin = hydrology.watershed(downstream, dem.shape, outlet)
    assert basin.sum() == acc[outlet]


def test_hand_is_zero_on_streams_and_positive_elsewhere():
    dem = hydrology.fill_sinks(_plane())
    downstream = hydrology.downstream_index(hydrology.d8_direction(dem))
    acc = hydrology.flow_accumulation(dem, downstream)
    streams = acc >= 10
    hand = hydrology.height_above_drainage(dem, downstream, streams)
    assert np.allclose(hand[streams], 0)
    assert np.nanmin(hand) >= 0
