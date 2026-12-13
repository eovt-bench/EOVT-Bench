# Baselines and allowed information

| Item | RGB Tracker PID | Oracle PID |
| --- | --- | --- |
| Image | Robot jaw RGB | Same RGB for common interface |
| Detection | YOLO11x person detector | Target-specific simulator sensor box |
| Initialization | Largest detected person, without target truth | Original-target truth sensor |
| Association | IoU, center motion and RGB appearance | Shared association on target-specific detections |
| Control | Bounding-box PID | Same PID implementation |
| Privileged policy input | No target position, identity, future path or reference event labels | Target box/facing and semantic ID from simulator |
| Online task support | STT, OR and IC | STT, OR and IC |

The RGB detector ignores target-truth task observations. Evaluator access to
simulator state for termination, progression and logging is distinct from
the policy's inputs. Oracle PID is a diagnostic reference, not a guaranteed
performance upper bound.

Exact parameters are in `configs/baselines/`. IC uses `_ic.json`.
Search yaw differs between configurations; do not replace those files with
an unspecified common search policy. Detector weights have frozen checksums.

## Runtime

`evaluation/runtime/` contains the modified Habitat-Lab/custom tracking driver.
All paths resolve relative to the repository. The runner keeps the original
300-step limit, distance/loss termination, control and event activation rules.
PID commands and simulator velocity multipliers are different quantities;
the full simulator configuration is under `configs/habitat/`.

IC activates a candidate at the first visible-to-invisible transition or
the existing estimated-event-step fallback. It preserves the
one-meter offset placement and subsequent environment motion. The original
target stays present; robot actions continue.

## OR and IC collection

The default runner records initialization and every actual simulator step,
including simulation timestamps, complete robot/actor transforms, action
commands, target-instance pixel counts, activation and termination. IC records
one Same plus all three Similar trials before scoring. A failed Same excludes
the event without inventing Similar outcomes. Actor motion is suppressed while
the additional person is hidden; robot policy actions continue throughout.

OR retains true visible masks and renders a target-only full projection from
the exact captured camera and articulated pose after the policy environment
closes. The 3x canvas preserves the central camera intrinsics. Mask alignment,
zero projection and clipping checks preserve invalid ratios as missing evidence.
Projection does not advance or teleport the policy environment.

Each current result records its evidence path/SHA-256, execution fingerprint
and scorer identifier. Each evidence attempt has a separate directory; aggregation
ignores these auxiliary files. Resume requires all evidence checks to pass.
`--episode-id` selects fixed cases; `--seed` sets Python/NumPy trial seeds.
The resolved simulator configuration and source checksums are retained in
`run_manifest_info.json`. Same/Similar use the same seed; environment motion can
still differ and the current scorer explicitly handles differing target paths.

```bash
python run_baseline.py --variant oracle_pid --task or --gpu 0 --resume
python run_baseline.py --variant rgb_tracker_pid --task ic --gpu 0 --resume
```

For offline scoring and cross-run comparisons, see [analysis](ANALYSIS.md).
