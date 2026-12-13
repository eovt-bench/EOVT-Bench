# Offline analysis

[中文](ANALYSIS.zh-CN.md) · [Evaluation protocol](../evaluation/PROTOCOL.md) · [Data fields](DATA_FORMAT.md)

Run the commands from the repository root with Python and NumPy. Replace
uppercase paths with your own files. Each result directory should contain one
final JSON per episode or event for one run. Keep summaries outside it. These
tools need saved evidence and do not start Habitat or run a policy.

## STT reference subsets

```bash
python evaluation/aggregate_results.py STT_DIR --task stt --stt-subset marked
```

The selector joins episode IDs to the fixed STT split using
`info.eovt_generation.potential_occlusion.occlusion_class`. Use `full` to
check coverage, `marked` for the union of `transient` and `occluded`, or choose
`clear`, `transient` or `occluded` individually. An episode contributes its
whole SR, TR and CR measurements once, regardless of its number of events.
The OR event list and the policy's actual visibility do not define this subset.

Check `episodes`, `expected_episodes` and `missing_episode_ids` together.
Missing episodes remain outside the measured denominator. Duplicate or unknown
IDs, unreadable files and incomplete selected metrics block subset analysis.
Omit the selector for custom episode IDs.

## OR timing and native outcomes

```bash
python evaluation/score_or_ic.py or FRAMES.jsonl.gz \
  --native-result RESULT.json --projection-source rendered --output OR_DIR/EVENT.json
python evaluation/aggregate_results.py OR_DIR --task or
```

The reference occlusion selects the event. The policy camera determines
whether the target is lost. Let P denote visible target pixels, A the image
area in pixels and Q the synchronized full target projection in pixels.

1. **Loss** requires 0.20 s with `P ≥ max(16, ceil(0.001 × A))`, followed by
   the first 0.15 s continuously below that threshold. The first invisible
   frame marks loss onset. Score only the first confirmed loss per rollout.
2. **Opportunity** requires `0.003 ≤ P/A ≤ 0.40`, `P/Q ≥ 0.25` and a distance
   of 0.8–8 m simultaneously for 0.20 s after loss confirmation.
3. **Recovery** requires a visible target within 3 m,
   `3000/(384 × 384) < P/A < 0.30` and no collision for 0.40 s. Following
   can start at opportunity onset. Both durations must be satisfied.

The window ends four seconds after loss onset, or earlier on collision or
native termination. A gap over 0.20 s breaks a continuous run. RSR and VOR
use confirmed losses as the denominator. CRR uses confirmed opportunities.
See the [scorer](../evaluation/or_current.py).

- Provide JSONL, a JSON array or a JSON object containing `records` or `frames`.
  Gzip is supported. Each frame needs `step` starting at zero, increasing
  `simulation_time_s` (or `world_time_s`), `image_width`, `image_height`,
  `target_pixels`, `target_distance_m` and `collision`.
- Supply the synchronized full target projection `Q`
  or `target_visibility_ratio`. A supplied `P` must match `target_pixels`.
  Explicit `Q` takes priority. Zero rules out an opportunity and null denotes
  unavailable evidence. Mark the projection source as `rendered` or
  `reconstructed`. This records provenance only. Apply any reconstruction
  calibration upstream and check comparability before pooling runs.
- `--native-result` reads a JSON object with an event ID and a `native` object.
  The latter can also accompany `records` directly. Supply inclusive `step`,
  optional `time_s`, `status` and binary or null `success`. For extended captures,
  supply the native endpoint.
  Conflicting endpoints fail. An administrative cut can leave unresolved
  outcomes censored. A confirmed recovery remains observed.

`mrs` counts steps. `mrt_s` averages recovery confirmation time minus loss
onset time over confirmed recoveries using simulation timestamps. Native
success uses every parsed final event, including those without a loss.
Missing native outcomes produce `native_unknown`, a null `native_sr_pct`
and `native_sr_bounds_pct`. Check file coverage separately. An absent result
file cannot be counted as a recorded event with unknown outcome.

## IC original-target following

1. **Screen Same.** Check normal completion, collision and close contact,
   final distance and heading, joint support over the last 0.48 s, and
   movement of both actors. Exclude all three Similar trials if Same fails.
2. **Judge Similar.** From actual distractor activation, compare complete
   paths using weighted DTW, discrete Fréchet distance, endpoint, length and
   heading. When the original target moves differently, use direct evidence
   of sustained following from distance, heading and time.
3. **Read the outcome.** `follow_original_target` indicates continued
   following. Loss, collision, sustained distractor preference or insufficient
   following can all yield `failure`. Only `F_DISTRACTOR_POSE` explicitly
   indicates sustained terminal distractor preference. The decision excludes OTPR.

See [thresholds](../evaluation/PROTOCOL.md#ic-qualify-same-before-judging-similar)
and [identity and termination fields](DATA_FORMAT.md).

## IC comparisons on common Same events

```bash
python evaluation/compare_ic.py --run A IC_DIR_A --run B IC_DIR_B
```

Repeat `--run NAME DIR` for each participant. The tool requires the same
event set across runs and recomputes the intersection of Same-qualified
events on every invocation. Each qualified event needs three valid binary
Similar labels. The original target and ordered distractors must agree on
the intersection. Supply `same.actor_name` or top-level `original_id` and
each Similar trial's `actor_name` or `candidate_id` when scoring. The comparison tool can recover these IDs from their checksum-bound IC evidence
under the run root.

`own` uses each run's eligible events. `common` uses `common_event_ids`.
Both report Same counts, Similar trial counts, original-target follow counts
and retention percentages. Empty denominators yield null. A failure alone
does not establish an identity switch.

## Ordered route audit

```bash
python evaluation/audit_route.py ROUTE_AUDIT.json TRACE.jsonl.gz
```

Use a captured per-episode audit with `target_routes[leg][vertex][xyz]`.
These ordered vertices must come from the original route. Goal coordinates
alone are insufficient. The audit requires additional capture data beyond
the baseline score JSON.

Pass post-physics JSONL with `target.position`, `route.arc_length_3d_m`,
`route.vertex_hits` and `route.route_finished`, or flat rows with `actual`
and those three route fields. The checker verifies progress from the start,
ordered vertex hits, positions and completion. The strict replay tolerance
defaults to 2e-5 m in XYZ and can be set with `--tolerance-m`. This engineering
check reports XZ and Y errors separately. It does not establish physical
contact or a universal height tolerance.

A policy may stop on a valid prefix. Read `independent_prefix_valid` and
`independent_complete` separately from the policy outcome. Invalid traces
exit with an error. Capture integrity and policy performance need independent
checks.
