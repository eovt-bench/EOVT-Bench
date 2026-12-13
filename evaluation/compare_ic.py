"""Compare eligible IC trials within each run and on the common Same events."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from ic_current import VERSION, identity_assignment
from shared_analysis import load_json_records


def _assignment(root, data):
    if data.get("original_id") is not None and data.get("similar_ids") is not None:
        return data
    # Earlier baseline scores stored the IDs only in the bound evidence.
    if not data.get("evidence"):
        raise ValueError("missing identity assignment, rescore the original IC event")
    path = (root / data["evidence"]).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("IC evidence outside the run directory")
    blob = path.read_bytes()
    if hashlib.sha256(blob).hexdigest() != data.get("evidence_sha256"):
        raise ValueError("IC evidence checksum mismatch")
    event = json.loads(blob)
    if event.get("episode_id", event.get("event_id")) != data["episode_id"]:
        raise ValueError("IC evidence event ID mismatch")
    assignment = identity_assignment(event)
    for field in ("original_id", "similar_ids"):
        if data.get(field) is not None and data[field] != assignment[field]:
            raise ValueError(f"IC evidence differs from the stored {field}")
    return assignment


def read_run(root):
    records, errors = load_json_records(root)
    if errors or not records:
        raise ValueError(f"{root}: missing or unreadable final results")
    events = {}
    for record in records:
        data = record["data"]
        key = data.get("episode_id")
        if not isinstance(key, str) or not key or key in events:
            raise ValueError(f"{root}: missing or duplicate event ID {key!r}")
        if data.get("identity_evaluator_version") != VERSION or type(data.get("same_success")) is not bool:
            raise ValueError(f"{key}: expected {VERSION} and boolean Same qualification")
        trials = data.get("similar_results")
        if not data["same_success"]:
            if trials not in (None, []):
                raise ValueError(f"{key}: unqualified Same has scored Similar trials")
            events[key] = None
            continue
        if not isinstance(trials, list) or len(trials) != 3 or any(
            not isinstance(t, dict) or t.get("behavior_label") not in {"follow_original_target", "failure"}
            or t.get("evidence_status", "valid") != "valid" for t in trials
        ):
            raise ValueError(f"{key}: expected three valid Similar labels")
        ids = _assignment(root, data)
        target, candidates = ids.get("original_id"), ids.get("similar_ids")
        if (not isinstance(candidates, list) or len(candidates) != 3
                or any(type(v) not in (int, str) or v == "" for v in [target, *candidates])
                or len(set([target, *candidates])) != 4):
            raise ValueError(f"{key}: missing or invalid target or distractor IDs")
        kept = sum(t["behavior_label"] == "follow_original_target" for t in trials)
        if data.get("similar_follow_original_count", kept) != kept:
            raise ValueError(f"{key}: retention count disagrees with labels")
        events[key] = ((target, *candidates), kept)
    return events


def _counts(events, ids):
    kept = sum(events[key][1] for key in ids)
    trials = 3 * len(ids)
    return dict(same_qualified=len(ids), similar_trials=trials, follow_original=kept,
                retention_pct=100 * kept / trials if trials else None)


def compare(runs):
    if len(runs) < 2:
        raise ValueError("supply at least two IC runs")
    reference = next(iter(runs.values()))
    if not reference or any(events.keys() != reference.keys() for events in runs.values()):
        raise ValueError("IC runs must cover the same nonempty event set")
    eligible = {name: {k for k, v in events.items() if v is not None} for name, events in runs.items()}
    common = set.intersection(*eligible.values())
    for key in sorted(common):
        if any(events[key][0] != reference[key][0] for events in runs.values()):
            raise ValueError(f"{key}: target or ordered distractor IDs differ")
    return dict(identity_evaluator_version=VERSION, input_events=len(reference),
                common_event_ids=sorted(common),
                runs={name: dict(own=_counts(events, eligible[name]), common=_counts(events, common))
                      for name, events in runs.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", nargs=2, action="append", metavar=("NAME", "DIR"), required=True)
    args = parser.parse_args()
    paths = {name: Path(path).resolve() for name, path in args.run}
    if len(paths) != len(args.run) or len(set(paths.values())) != len(paths):
        parser.error("use distinct run names and directories")
    try:
        report = compare({name: read_run(root) for name, root in paths.items()})
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
