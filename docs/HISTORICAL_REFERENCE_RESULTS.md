# Baseline reference results

These reference measurements use recorded runs and the [evaluation protocol](../evaluation/PROTOCOL.md).
Independent review is pending. Per-episode results are not distributed.

Rates are percentages. Brackets show 95% percentile intervals from 2,000
layout-cluster bootstrap draws with seed 20261121. The analysis groups
records by layout in episode ID order and keeps each IC event together.

## STT

Each complete episode contributes equally.

| Method | Episodes | SR | TR | CR |
| --- | --- | --- | --- | --- |
| RGB Tracker PID | 1800 | 44.00 [41.11, 46.83] | 65.20 [62.98, 67.38] | 0.06 [0.00, 0.17] |
| Oracle PID | 1800 | 36.94 [34.11, 39.72] | 61.42 [59.08, 63.61] | 0.06 [0.00, 0.17] |

## OR

The event count includes all indexed rollouts. RSR and VOR use only confirmed runtime
losses as their denominator. CRR uses confirmed observation opportunities.
MRS averages the number of steps from loss onset to recovery confirmation
over recovered events. Both runs use offline reconstruction of the full
target projection. Check projection comparability before pooling results
with directly rendered runs.

| Method | Events | RSR | VOR | CRR | MRS (steps) |
| --- | --- | --- | --- | --- | --- |
| RGB Tracker PID | 630 | 8.20 [5.58, 10.69] | 8.90 [6.43, 11.45] | 92.11 [78.57, 100.00] | 30.40 [26.38, 34.79] |
| Oracle PID | 630 | 7.22 [4.87, 9.59] | 11.06 [7.64, 14.39] | 65.31 [51.06, 80.39] | 27.47 [24.85, 30.04] |

## IC

Valid Same counts controls with evaluable evidence. Qualified Same counts
controls that pass geometric screening. RFR is the percentage of valid
controls that fail this screening. DSR is unavailable (—) because a failed
Similar trial can also result from loss or collision. See the
[IC decision rules](../evaluation/PROTOCOL.md#ic-qualify-same-before-judging-similar)
for how the evaluator judges continued following of the original target.

| Method | Valid Same | Qualified Same | RFR | DSR |
| --- | --- | --- | --- | --- |
| RGB Tracker PID | 630 | 162 | 74.29 [71.02, 77.55] | — |
| Oracle PID | 630 | 114 | 81.90 [79.19, 84.46] | — |
