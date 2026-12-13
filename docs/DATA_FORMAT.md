# Data and output fields

## Canonical task files

| Task | File | Records |
| --- | --- | --- |
| STT | `episodes/STT/val/val.json.gz` | 1,800 |
| OR | `episodes/OR/val/val.json.gz` | 630 |
| IC | `episodes/IC/val/val.json.gz` | 630 |

Each decompresses to `{"episodes": [...]}`. These native Habitat records are
the executable interface. The index is `episodes/index/all_episodes.json.gz`.
Additional manifests are under `episodes/metadata/`.

| Field | Meaning |
| --- | --- |
| `episode_id` | Unique episode/event identifier |
| `scene_id` | Relative stage/scene path under repository root |
| `scene_dataset_config` | Relative scene-dataset configuration |
| `start_position`, `start_rotation` | Native episode start; do not substitute for robot state |
| `goals` | Ordered target navigation goals with positions |
| `info.robot_position`, `info.robot_rotation` | Robot initial state consumed by custom task |
| `info.main_humanoid_name` | Original target asset ID |
| `info.instruction` | Language description/instruction |
| `info.eovt_generation` | Reference-generation metadata and navigation resources |
| `info.eovt_task` | OR/IC event and trial definition |

The bundled custom environment defines coordinate/rotation use and action
interpretation. Source fields are preserved rather than converted into a new
coordinate convention.

## OR event

`info.eovt_task` contains `event_id`, `source_episode_id`, `layout_id`,
`scene_category`, `source_event_index`, `event_arc_length_m`,
`pre_clear_length_m`, `post_clear_length_m`, and `selection_criteria`.

The frozen selection is pre-clear length **>2.5 m**, occlusion length
**>=0.5 m**, with no additional post-event reappearance requirement.
These reference lengths are not runtime visibility observations.
Use synchronized `step`, `simulation_time_s` (or `world_time_s`), `target_pixels`,
`image_height`, `image_width`, `target_distance_m`, `collision` and
`env_episode_over`. Provide `Q` or `target_visibility_ratio` to assess
observation opportunities. See [OR scoring](../evaluation/PROTOCOL.md)
and [input requirements](ANALYSIS.md).

## IC trials

Each event has one `same` and three `similar` trials, with three distinct
candidate actors excluding the original target.
The original target, descriptions, selection seed and candidates are frozen
in the metadata; methods do not resample them independently.
Published candidate assignments are not restricted to the same gender.

The original target remains present and an additional actor is activated.
The robot continues to execute closed-loop actions. Supply complete
trajectories with robot and actor poses, timestamps, person IDs, activation
flags and termination evidence. The [scorer](../evaluation/ic_current.py)
accepts nested poses or flat fields including `robot_position`,
`robot_heading_rad`, `original_position` and `distractor_position`.

Use `same.actor_name` or `original_id` for the original target. For each
Similar trial use `actor_name` or `candidate_id` for its distractor. The
scorer checks recorded `original_id` and nested `target` and `candidate`
identity fields (`identity` or `actor_id`) against the assignment. The Same
control must have no active distractor.

Supply `end_reason` or `status` per trial. Native `lost` and `collision`
map to `Lost` and `Collision`. For PID captures, `stop_called` counts as
normal completion only when `finish`, `env_episode_over`, `task_is_stop_called`
and `route_completed` are all true and there is no timeout, loss or collision.
A normal run can still fail Same geometry.

## Scored records

- STT records include `success`, `following_rate` and `collision`.
- OR records include `actual_loss`, `opportunity`, `recovered`, `censored`,
  `rsr`, `vor` and `crr`. Unresolved outcomes remain null. Use
  `recovery_delay_s` for simulation seconds and `recovery_delay_steps` for
  steps. The native outcome is recorded separately in `native_success`.
- IC records include `same_success`, `original_id`, `similar_ids`,
  `similar_count`, `similar_follow_original_count` and `effective_follow_ratio`.
  After Same qualification each entry in `similar_results` carries a
  `behavior_label` of `follow_original_target` or `failure`. A colliding
  Same is excluded. A colliding eligible Similar counts as failure.

The scorer preserves supplied `layout`, `layout_id`, `scene_category` and
`source_episode_id` context. For OR, provide it in the wrapper object or the
first frame; for IC, provide it on the event object. Use an explicit
`layout`/`layout_id` for custom event names. The aggregator requires real
layout evidence when bootstrap is enabled.

`finish=false` or `status=Lost` alone does not mean a damaged result:
completed failures are outcomes. Missing records, malformed JSON and wrong
trial structures are data issues.
`*_info.json`, status files and videos are not independent samples.
Current baseline results also contain `evidence`, `evidence_sha256` and
`execution_fingerprint`. Evidence is stored under an event's `*_evidence/`
directory, with one unique attempt per execution. OR provides `frames.jsonl`
and synchronized masks; IC provides `ic_event.json`, complete trial trajectories
and termination records. These auxiliary directories are not result samples.

`examples/selection.json` links one Industrial event to its source episode.
The three files in `examples/episodes/` are matched real inputs. Users generate scored records
from their own runs.
