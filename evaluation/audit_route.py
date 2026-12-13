"""Check an ordered post-physics trace against a captured target_routes audit."""
from __future__ import annotations

import argparse
import gzip
import json
import math
from pathlib import Path


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError("expected a finite number")
    return value


def _xyz(point):
    if not isinstance(point, (list, tuple)) or len(point) != 3:
        raise ValueError("expected XYZ coordinates")
    return tuple(map(_number, point))


def _edges(routes):
    edges = []
    arc = 0.0
    for leg in routes:
        if len(leg) < 2:
            raise ValueError("empty route segment")
        points = list(map(_xyz, leg))
        if edges and points[0] != edges[-1][1]:
            raise ValueError("disconnected route segments")
        previous = arc
        for start, end in zip(points, points[1:]):
            # Match the recorder's arc accumulation at the final stationary frames.
            distance = math.sqrt(sum((a - b) ** 2 for a, b in zip(start, end)))
            if distance:
                edges.append((start, end, arc, arc + distance))
                arc += distance
        if not math.isfinite(arc) or arc == previous:
            raise ValueError("invalid route segment length")
    if not edges:
        raise ValueError("missing target_routes")
    return edges


def audit_trace(routes, trace, tolerance=2e-5):
    """Strict 3D replay check. A valid early prefix can be incomplete."""
    if _number(tolerance) < 0:
        raise ValueError("negative distance tolerance")
    edges = _edges(routes)
    length = edges[-1][3]
    hits = stalled = longest = 0
    previous = max_error = max_xz = max_y = 0.0
    complete = None
    for index, row in enumerate(trace):
        state = row.get("route", row)
        position = _xyz(row["target"]["position"] if "route" in row else row["actual"])
        step = row.get("step", index)
        if type(step) is not int or step != index:
            raise ValueError(f"nonconsecutive step at sample {index}")
        arc = _number(state["arc_length_3d_m"])
        if (index == 0 and arc != 0) or not max(0, previous - 1e-10) <= arc <= length + 1e-10:
            raise ValueError(f"invalid route progress at sample {index}")
        start, end, low, high = edges[min(hits, len(edges) - 1)]
        if arc > high + 1e-10:
            raise ValueError(f"skipped route vertex at sample {index}")
        weight = min(1.0, max(0.0, (arc - low) / (high - low)))
        expected = [a + weight * (b - a) for a, b in zip(start, end)]
        error = math.dist(position, expected)
        max_error = max(max_error, error)
        max_xz = max(max_xz, math.hypot(position[0] - expected[0], position[2] - expected[2]))
        max_y = max(max_y, abs(position[1] - expected[1]))
        if error > tolerance:
            raise ValueError(f"route deviation at sample {index}: XYZ={error:g} m, "
                             f"Y={position[1] - expected[1]:g} m")
        if hits < len(edges) and arc >= high - 1e-12:
            hits += 1
        if type(state["vertex_hits"]) is not int or state["vertex_hits"] != hits:
            raise ValueError(f"vertex count mismatch at sample {index}")
        complete = state["route_finished"]
        if type(complete) is not bool or complete != (hits == len(edges)):
            raise ValueError(f"inconsistent route completion at sample {index}")
        stalled = stalled + 1 if index and previous < length and arc - previous <= 1e-7 else 0
        longest = max(stalled, longest)
        if stalled > 20:
            raise ValueError(f"route stalled at sample {index}")
        previous = arc
    if complete is None:
        raise ValueError("empty trace")
    return dict(independent_prefix_valid=True, independent_complete=complete,
                independent_max_xyz_error_m=max_error, independent_vertex_hits=hits,
                independent_total_edges=len(edges), independent_max_no_progress=longest,
                independent_arc_progress_m=previous, max_xz_error_m=max_xz,
                max_abs_y_error_m=max_y, tolerance_m=tolerance)


def read_trace(path, source_id):
    event_id = None
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            key = row.get("route", row).get("episode_id")
            if key is not None:
                if event_id is not None and event_id != key:
                    raise ValueError("mixed trace episode IDs")
                if source_id and key.split("__event_", 1)[0] != source_id.split("__event_", 1)[0]:
                    raise ValueError("trace and route source episode IDs differ")
                event_id = key
            yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path, help="Single JSON object with ordered target_routes")
    parser.add_argument("trace", type=Path, help="Post-physics JSONL or JSONL.gz")
    parser.add_argument("--tolerance-m", type=float, default=2e-5, help="Strict replay XYZ tolerance")
    args = parser.parse_args()
    try:
        audit = json.loads(args.audit.read_text(encoding="utf-8"))
        rows = read_trace(args.trace, audit.get("episode_id"))
        report = audit_trace(audit["target_routes"], rows, args.tolerance_m)
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
