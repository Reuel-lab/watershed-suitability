"""Settings for the watershed and suitability analysis."""

SEED = 11

# 400 x 400 cells at 20 m: an 8 km by 8 km area.
ROWS = 400
COLS = 400
CELL_M = 20.0
CELL_AREA_HA = CELL_M**2 / 10_000

# A cell starts a stream once this much land drains through it.
STREAM_THRESHOLD_KM2 = 0.5

# Planning constraints for the irrigation scheme example.
RIPARIAN_BUFFER_M = 30.0  # common planning setback from watercourses
MAX_SLOPE_DEG = 15.0  # steeper land is excluded
MIN_HAND_M = 1.5  # land this close above the stream is treated as flood-prone

# Suitability curves: where each criterion scores 1 (best) and 0 (worst).
SLOPE_BEST_DEG, SLOPE_WORST_DEG = 2.0, 12.0
DISTANCE_BEST_M, DISTANCE_WORST_M = 100.0, 1500.0
HAND_IDEAL_M = (3.0, 25.0)  # high enough to stay dry, low enough to pump to
HAND_ZERO_M = (1.5, 60.0)  # 60 m: a practical pumping head for small schemes

# Pairwise comparisons for the analytic hierarchy process (Saaty scale).
# Order: slope, distance to stream, height above nearest drainage.
CRITERIA = ("slope", "distance_to_stream", "height_above_drainage")
AHP_MATRIX = (
    (1.0, 2.0, 3.0),
    (1 / 2, 1.0, 2.0),
    (1 / 3, 1 / 2, 1.0),
)

# Candidate sites: connected areas scoring at least this, and at least this big.
HIGH_SUITABILITY = 0.85
MIN_SITE_HA = 20.0
