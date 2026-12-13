# Evaluation protocol

See the [offline analysis guide](../docs/ANALYSIS.md) for input formats,
subset selection, common Same comparisons and route checks.

## STT

SR, TR and CR use the existing episode-level `success`, `following_rate`
and `collision` values. Average episodes; do not pool their time steps.

## OR: actual loss, an observation opportunity, then stable following

The reference event index uses 0.25 m sampling, a 2.0 m observer lag,
9 rays with at least 5 blocked, a pre-clear length >2.5 m and an occlusion
length >=0.5 m. These filters provide common task indices. They do not assert
that the executing policy necessarily loses the target.

Use synchronized target-instance masks and genuine simulation timestamps.
A continuous visible interval of 0.20 s establishes initial observation.
Visibility requires at least `max(16, ceil(0.001 * image_area))` target pixels.
Use the first subsequent invisible interval lasting at least 0.15 s. Its
first frame marks loss onset. Exclude events without a confirmed loss from
the recovery denominator. A time gap over 0.20 s breaks a continuous run.

After loss confirmation, an observation opportunity requires all of these
conditions for at least 0.20 s.

- Target pixels divided by image area lie in [0.003, 0.40].
- Visible pixels divided by complete target projection pixels reach 0.25.
- Robot-to-target distance lies in [0.8, 8] metres.

For direct rendering, use the captured camera and target pose in a target-only
scene. The recorder checks alignment and clipping. Unavailable projection
evidence remains unknown. Keep the projection source with the result.

Following requires distance at most 3 m, target pixel fraction strictly
between 3000 / (384 × 384) and 0.30, and no collision. It must last 0.40 s
and may begin at opportunity onset. Recovery is confirmed once both required
durations are met. End the search at the earliest of four seconds after loss
onset, collision or native termination. Exclude extended captures from scoring.

At most one loss/opportunity/recovery sequence is scored per indexed rollout:
the first confirmed runtime loss after initial visibility. Reference index
membership alone is not evidence that the loss was geometrically associated
with that reference interval.

```text
RSR = recovered / actual runtime loss events
VOR = observation opportunities / actual runtime loss events
CRR = recovered / observation opportunities
MRT = mean(recovery confirmation time - loss onset time), recovered only, seconds
```

An administrative cut is censored. Known task termination or collision is
an observed endpoint. Unknown projection evidence is retained explicitly;
if an outcome remains unobserved, return null and bounds, not a fabricated
failure or a reduced denominator. A confirmed recovery is already known even
if the full window was not subsequently recorded.

See the [scorer](or_current.py) and [thresholds](../configs/evaluation/or_visibility.json).

## IC: qualify Same before judging Similar

Each event contains 1 Same control and 3 trials with distinct recorded
appearance-neighbor IDs. The original target remains present; the additional
person is a distractor. Robot actions continue in closed loop. Use the recorded
poses and activation boundaries for each trial.

Same geometric qualification requires normal completion, no recorded
collision or <0.5 m contact proxy, final original-target distance 1–3 m,
final horizontal heading error <=45 degrees, at least 80% joint support in
the final 0.48 simulation seconds, and both complete paths >=0.08 m.
Geometric qualification is a separate field, not a reconstruction of missing
original evaluator success or semantic visibility.

For an eligible event, compare trajectories from actual Similar activation
to each trial's own final record, interpolating only the Same start boundary.
Do not crop to a common prefix or common end time, or fit a spatial transform.
Resample spatially at <=0.05 m. Use endpoint-anchored weighted DTW (squared
XZ distance, diagonal weight 2, horizontal/vertical weight 1, denominator
m+n), discrete Frechet distance, endpoint error and path-length difference.
Heading correspondence follows that spatial DTW, not favorable orientation
matching; all raw poses remain available for time-weighted heading coverage.

Thresholds: DTW RMS <=0.75 m, Frechet <=1.5 m, endpoint <=1.0 m, path-length
difference <=max(0.5 m, 35% of Same), heading difference <=45 degrees for >=80%
of each side's duration. These tests form one success route. They are not
individually compulsory for every positive trial.

When target motion itself differs substantially, do not use the Same robot
path as a hard gate. Instead test direct original-target support: distance
0.5–3.0 m, horizontal body heading error <=45 degrees, without clear distractor
preference. The latter needs distractor distance 0.5–3.0 m, heading <=45
degrees, angle advantage >=15 degrees and actual person-bearing separation
>=25 degrees.

Terminal support uses the last 1.0 second: >=60% duration, >=0.5 s continuous
support, >=0.5 s observed duration, and the last frame must support the label.
The pose fallback additionally requires >=60% whole-trial original support.
Real timestamps are mandatory; gaps >0.2 s are input errors. Lost, collision
and the existing close-contact proxy are failures. Sustained terminal
distractor preference overrides a matching robot path.

Public labels are `follow_original_target` and `failure`. Failure is not
automatically an identity switch. OTPR is optional audit information only;
no OTPR threshold contributes to the binary decision. These are behavioral
criteria, not direct access to the model's internal identity decision.

See the [IC scorer](ic_current.py) and [decision rules](ic_rules.py).
The implementation has been regression tested on frozen development pairs.
Independent human validation is still pending.

## Run and aggregate

```bash
python evaluation/score_or_ic.py or frames.json --output or_result.json
python evaluation/score_or_ic.py ic ic_event.json --output ic_result.json
```

The OR input is JSONL, a JSON list, or a JSON object containing `records`
(accepted alias: `frames`). IC input
contains `same` and exactly three `similar` trial objects with person IDs.

Report Same eligibility, eligible Similar count, original-target-following
count and `effective_follow_ratio`. Keep exclusions separate from failures.
Use layout-cluster bootstrap (2,000 draws, seed 20261121, percentile 95% CI).
Aggregate IC trials within event before resampling layouts.
Custom event IDs require explicit `layout` or `layout_id` context. With
bootstrap enabled, missing layout evidence is an error.

Keep one run per result directory. Incompatible scoring rules cannot be pooled.
