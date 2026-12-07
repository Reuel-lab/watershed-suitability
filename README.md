# Watershed delineation and irrigation site suitability

This project delineates streams and watersheds from a digital elevation model (DEM), then ranks land inside the watershed for a smallholder irrigation scheme with a weighted multi-criteria analysis. It reproduces the hydrological and site suitability workflows I ran in ArcGIS and QGIS for client projects, written in Python so every step can be inspected and tested.

**The data are simulated.** The DEM is an 8 km by 8 km valley generated in code at 20 m resolution, with ridges, hills, smooth relief and 25 small closed depressions. It contains no client data and shows no real place.

## Results

| Measure | Value |
| --- | ---: |
| Main watershed | 36.99 km² |
| Sub-catchment above the proposed intake | 15.61 km² |
| Stream length (cells draining at least 0.5 km²) | 44.5 km |
| Drainage density | 0.76 km per km² |
| Relief within the watershed | 490 m |
| Cells raised by sink filling | 4,770 |

![Streams and watersheds](reports/figures/01_streams_watersheds.png)

Within the watershed, 25.7% of the land scores as highly suitable (0.85 or above), and 9.9% is excluded by a constraint. Seven connected areas of at least 20 ha score highly. The five best are labelled on the map below.

| Site | Area (ha) | Mean score |
| --- | ---: | ---: |
| S1 | 166.7 | 0.935 |
| S2 | 55.8 | 0.930 |
| S3 | 197.2 | 0.925 |
| S4 | 249.4 | 0.924 |
| S5 | 129.5 | 0.912 |
| S6 | 25.6 | 0.912 |
| S7 | 37.3 | 0.905 |

![Suitability map](reports/figures/04_suitability.png)

The ranking holds up when the weights change. Raising or lowering any one criterion's weight by 20% moves the highly suitable area by no more than 2.2%, and the top site stays highly suitable in every case (`reports/weight_sensitivity.csv`).

## Method

**Hydrology** (`src/wsa/hydrology.py`)

1. **Sink filling** with the priority-flood algorithm (Barnes et al., 2014), which floods the DEM from its edges so every cell drains off the map. A small epsilon gives filled flats a gradient.
2. **Flow direction** by the D8 method: each cell drains to the steepest of its eight neighbours.
3. **Flow accumulation**: the number of cells draining through each cell, computed from the highest cell down.
4. **Streams**: cells draining at least 0.5 km².
5. **Watersheds**: every cell upstream of the main outlet, and of a proposed river intake on the main channel.
6. **Height above nearest drainage (HAND)**: the drop from each cell to the stream cell its flow path first reaches, used as a measure of flood exposure.

**Suitability** (`src/wsa/suitability.py`)

| Criterion | Best score | Zero score | AHP weight |
| --- | --- | --- | ---: |
| Slope | 2° or less | 12° or more | 0.540 |
| Distance to stream (water access) | 100 m or less | 1,500 m or more | 0.297 |
| Height above drainage (flood safety and pumping head) | 3–25 m | below 1.5 m or above 60 m | 0.163 |

The weights come from a pairwise comparison matrix by the analytic hierarchy process (AHP). Its consistency ratio is 0.008, well under the usual 0.10 limit. Each criterion is rescaled to a 0–1 score with linear curves, and the weighted sum is set to zero where a constraint applies:

| Constraint | Area excluded |
| --- | ---: |
| Within a 30 m riparian buffer | 210.7 ha |
| Less than 1.5 m above drainage (flood-prone) | 274.6 ha |
| Slope above 15° | 0 ha |

No land in the simulated valley is steeper than 15°, so slope affects the result only through its score.

![Terrain inputs](reports/figures/02_terrain_inputs.png)

![Criterion scores](reports/figures/03_criterion_scores.png)

## Run it

```bash
pip install -r requirements.txt
python scripts/run_analysis.py   # rebuilds every table in reports/ and every figure
python -m pytest -q              # 9 tests
```

Thresholds, scoring curves, constraints and the AHP matrix are all in `src/wsa/config.py`.

## Applying it to real data

The same code runs on a real DEM, such as SRTM or Copernicus GLO-30, once it is read into a NumPy array in a projected coordinate system, for example with `rasterio`. In ArcGIS Pro, the hydrology steps match the Fill, Flow Direction, Flow Accumulation and Watershed tools, and the overlay matches Weighted Overlay. A real study would add land cover, soils and land tenure as criteria and check candidate sites in the field.

## Reference

Barnes, R., Lehman, C. and Mulla, D. (2014). Priority-flood: An optimal depression-filling and watershed-labeling algorithm for digital elevation models. *Computers & Geosciences*, 62, 117–127.
