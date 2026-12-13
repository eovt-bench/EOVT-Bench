"""Score OR up to native termination using synchronized simulation time."""
from __future__ import annotations

import bisect
import math
from dataclasses import asdict, dataclass

from or_visibility_legacy_v01 import ORConfig, enrich

VERSION = "eovt-or-native-time"
EPS = 1e-8


@dataclass(frozen=True)
class Config:
    version: str = VERSION
    visible_min_pixels: int = 16
    visible_fraction: float = 0.001
    initial_duration_s: float = 0.2
    loss_duration_s: float = 0.15
    image_fraction_min: float = 0.003
    image_fraction_max: float = 0.4
    target_visibility_min: float = 0.25
    observation_distance_min_m: float = 0.8
    observation_distance_max_m: float = 8.0
    opportunity_duration_s: float = 0.2
    following_duration_s: float = 0.4
    follow_distance_min_m: float = 0.0
    follow_distance_max_m: float = 3.0
    follow_fraction_min: float = 3000 / (384 * 384)
    follow_fraction_max: float = 0.3
    recovery_window_s: float = 4.0
    maximum_evidence_gap_s: float = 0.2
    use_usable_observation_for_loss: bool = False
    serial_confirmation: bool = False


CFG = Config()


def _first_run(mask, times, duration, start, end):
    onset = None
    for i in range(start, end + 1):
        if mask[i] is not True:
            onset = None
            continue
        if onset is None or times[i] - times[i - 1] > CFG.maximum_evidence_gap_s + EPS:
            onset = i
        if times[i] - times[onset] + EPS >= duration:
            return onset, i
    return None


def _native_end(rows, native):
    end = len(rows) - 1
    step = native.get("step")
    if step is not None:
        if type(step) is not int or not 0 <= step <= end:
            raise ValueError("native step outside the recorded trace")
        end = step
    for i, row in enumerate(rows):
        if row.get("after_legacy_termination") is True:
            if i == 0:
                raise ValueError("no native frames before the capture extension")
            end = min(end, i - 1)
            break
        if row.get("env_episode_over") is True:
            end = min(end, i)
            break
    if step is not None and step != end:
        raise ValueError("conflicting native endpoints")
    reason = native.get("status") or rows[end].get("termination_reason")
    known = (step is not None or end < len(rows) - 1 or rows[end].get("env_episode_over") is True
             or reason in {"route_finished", "route_completed", "episode_over", "max_steps",
                           "Lost", "Collision", "lost", "collision", "NORMAL", "COMPLETE",
                           "environment_episode_over", "original_distance_abort"})
    return end, known


def _opportunity(row):
    fraction = row["target_fraction"]
    if not (CFG.observation_distance_min_m <= row["target_distance_m"] <= CFG.observation_distance_max_m
            and CFG.image_fraction_min <= fraction <= CFG.image_fraction_max):
        return False
    if row.get("projection_verified") is False or row.get("visibility_invalid_reason"):
        return None
    if "Q" in row:
        q = row["Q"]
        if q is None:
            return None
        if isinstance(q, bool) or not isinstance(q, (int, float)) or not math.isfinite(q) or q < 0:
            raise ValueError("invalid complete target projection Q")
        return q > 0 and row["target_pixels"] / q >= CFG.target_visibility_min
    ratio = row.get("target_visibility_ratio")
    if ratio is None:
        return None
    if isinstance(ratio, bool) or not isinstance(ratio, (int, float)) or not 0 <= ratio <= 1:
        raise ValueError("invalid target_visibility_ratio")
    return ratio >= CFG.target_visibility_min


def score_event(rows, native=None):
    """Score the first confirmed loss up to the native endpoint, inclusive."""
    if not rows:
        raise ValueError("empty OR evidence")
    native = {} if native is None else native
    if not isinstance(native, dict) or any(not isinstance(r, dict) for r in rows):
        raise ValueError("expected native metadata and frame objects")
    end, known = _native_end(rows, native)
    times, visible, opportunity, following, collisions = [], [], [], [], []
    config = ORConfig(visible_min_pixels=CFG.visible_min_pixels, visible_fraction=CFG.visible_fraction,
                      follow_distance_m=CFG.follow_distance_max_m,
                      follow_pixel_fraction_lower=CFG.follow_fraction_min,
                      follow_pixel_fraction_upper=CFG.follow_fraction_max)
    for i, raw in enumerate(rows[:end + 1]):
        if type(raw.get("step")) is not int or raw["step"] != i:
            raise ValueError("OR evidence must be contiguous from step zero")
        t = raw.get("simulation_time_s", raw.get("world_time_s"))
        if (isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t)
                or (times and t <= times[-1])):
            raise ValueError("simulation timestamps must be finite and strictly increasing")
        if "P" in raw and raw["P"] != raw.get("target_pixels"):
            raise ValueError("P and target_pixels disagree")
        if "Q" not in raw and "target_visibility_ratio" not in raw:
            raise ValueError("supply Q or target_visibility_ratio, using null for missing evidence")
        if raw.get("collision") not in (0, 1):
            raise ValueError("missing or invalid collision observation")
        row = enrich(raw, config)
        times.append(t)
        visible.append(row["visible"])
        opportunity.append(_opportunity(row))
        following.append(row["following"])
        collisions.append(bool(row["collision"]))

    terminal_time = native.get("time_s")
    if terminal_time is not None:
        if (isinstance(terminal_time, bool) or not isinstance(terminal_time, (int, float))
                or not math.isclose(times[-1], terminal_time, rel_tol=0, abs_tol=1e-7)):
            raise ValueError("native timestamp disagrees with the trace")
    success = native.get("success")
    if success is not None and (success not in (0, 1) or not known):
        raise ValueError("native success requires a binary outcome and recorded termination")
    result = dict(protocol_version=VERSION, protocol=asdict(CFG), scope="native",
                  native_end_index=end, native_endpoint_known=known, native_success=success,
                  actual_loss=False, opportunity=False, recovered=False, censored=False,
                  rsr=None, vor=None, crr=None, lost_step=None, recovery_delay_steps=None,
                  recovery_confirmed_step=None, recovery_delay_s=None,
                  large_time_gaps=sum(b - a > CFG.maximum_evidence_gap_s + EPS
                                      for a, b in zip(times, times[1:])))
    initial = _first_run(visible, times, CFG.initial_duration_s, 0, end)
    if initial is None:
        return dict(result, status="initial_visibility_not_established")
    loss = _first_run([not v for v in visible], times, CFG.loss_duration_s, initial[1] + 1, end)
    if loss is None:
        return dict(result, status="no_runtime_loss")
    onset, confirmed = loss
    deadline = times[onset] + CFG.recovery_window_s
    last = bisect.bisect_right(times, deadline + EPS) - 1
    contact = next((i for i in range(confirmed, last + 1) if collisions[i]), None)
    if contact is not None:
        last = contact
    endpoint = known or last < end or times[last] + EPS >= deadline or contact is not None
    result.update(actual_loss=True, lost_step=onset, loss_confirmed_step=confirmed,
                  lost_time_s=times[onset], window_end_step=last, recovery_deadline_s=deadline)
    observed = _first_run(opportunity, times, CFG.opportunity_duration_s, confirmed + 1, last)
    if observed is None:
        unknown = not endpoint or None in opportunity[confirmed + 1:last + 1]
        return dict(result, status="censored_before_opportunity" if unknown else "no_observation_opportunity",
                    censored=unknown, rsr=None if unknown else 0, vor=None if unknown else 0)
    begin, established = observed
    result.update(opportunity=True, vor=1, reappeared_step=begin,
                  reappearance_confirmed_step=established, opportunity_time_s=times[established])
    # Following may overlap opportunity confirmation in the same observed interval.
    recovery = _first_run(following, times, CFG.following_duration_s, begin, last)
    if recovery is None:
        return dict(result, status="visible_but_not_recovered" if endpoint else "censored_before_recovery",
                    censored=not endpoint, rsr=0 if endpoint else None, crr=0 if endpoint else None)
    finish = max(established, recovery[1])
    return dict(result, status="recovered", recovered=True, rsr=1, crr=1,
                recovery_start_step=recovery[0], recovery_confirmed_step=finish,
                recovery_time_s=times[finish], recovery_delay_steps=finish - onset,
                recovery_delay_s=times[finish] - times[onset],
                recovery_after_opportunity_s=times[finish] - times[established])


def aggregate_events(results):
    """Keep actual-loss denominators and unknown outcomes explicit."""
    if any(r.get("protocol_version") != VERSION for r in results):
        raise ValueError("Do not aggregate mixed OR protocols")
    loss=[r for r in results if r["actual_loss"]]
    opportunity=[r for r in loss if r["opportunity"]]
    recovered=[r for r in loss if r["recovered"]]
    unknown=[r for r in loss if r["rsr"] is None]
    unknown_opportunity=[r for r in loss if r["vor"] is None]
    delays = [r["recovery_time_s"] - r["lost_time_s"] for r in recovered
              if r.get("recovery_time_s") is not None and r.get("lost_time_s") is not None]
    if any(not math.isfinite(t) or t < 0 for t in delays):
        raise ValueError("Invalid recovery timestamps")
    return dict(protocol_version=VERSION,total_events=len(results),
        actual_loss_events=len(loss),opportunity_events=len(opportunity),
        recovered_events=len(recovered),censored_events=len(unknown),
        no_runtime_loss_events=sum(r["status"]=="no_runtime_loss" for r in results),
        rsr=len(recovered)/len(loss) if loss and not unknown else None,
        vor=len(opportunity)/len(loss) if loss and not unknown_opportunity else None,
        crr=len(recovered)/len(opportunity) if opportunity and not any(r["crr"] is None for r in opportunity) else None,
        rsr_bounds=[len(recovered)/len(loss),(len(recovered)+len(unknown))/len(loss)] if loss else None,
        mrs=sum(r["recovery_delay_steps"] for r in recovered)/len(recovered) if recovered else None,
        mrt_s=sum(delays)/len(delays) if delays and len(delays) == len(recovered) else None)
