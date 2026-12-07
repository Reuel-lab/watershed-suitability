# Results summary (simulated 8 × 8 km area)

| measure                      |   value | unit                     |
|:-----------------------------|--------:|:-------------------------|
| Study area                   |   64    | km²                      |
| Main watershed               |   36.99 | km²                      |
| Sub-catchment above intake   |   15.61 | km²                      |
| Stream length                |   44.5  | km (cell-count estimate) |
| Drainage density             |    0.76 | km per km²               |
| Cells raised by sink filling | 4770    | cells                    |
| Relief within the watershed  |  489.82 | m                        |

AHP weights (consistency ratio 0.008):

| criterion             |   weight |
|:----------------------|---------:|
| slope                 |    0.54  |
| distance_to_stream    |    0.297 |
| height_above_drainage |    0.163 |

|                      |   area_ha |   share_pct |
|:---------------------|----------:|------------:|
| Excluded             |     365   |         9.9 |
| Low (<0.50)          |     300.2 |         8.1 |
| Moderate (0.50–0.85) |    2082.3 |        56.3 |
| High (≥0.85)         |     951.8 |        25.7 |

| site   |   area_ha |   mean_score |   label_row |   label_col |
|:-------|----------:|-------------:|------------:|------------:|
| S1     |     166.7 |        0.935 |          95 |         255 |
| S2     |      55.8 |        0.93  |         173 |         131 |
| S3     |     197.2 |        0.925 |         132 |         238 |
| S4     |     249.4 |        0.924 |         244 |          49 |
| S5     |     129.5 |        0.912 |          86 |         362 |
| S6     |      25.6 |        0.912 |         272 |         158 |
| S7     |      37.3 |        0.905 |          36 |         142 |

| criterion             | weight_change   |   high_area_ha |   change_vs_base_pct | best_site_still_high   |
|:----------------------|:----------------|---------------:|---------------------:|:-----------------------|
| slope                 | -20%            |          953.8 |                  0.2 | True                   |
| slope                 | +20%            |          971.5 |                  2.1 | True                   |
| distance_to_stream    | -20%            |          955.5 |                  0.4 | True                   |
| distance_to_stream    | +20%            |          952.6 |                  0.1 | True                   |
| height_above_drainage | -20%            |          973   |                  2.2 | True                   |
| height_above_drainage | +20%            |          950.4 |                 -0.2 | True                   |
