"""Command-line entry points for the OR and IC scorers."""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

from ic_behavior import score_event as score_ic
from or_current import score_event as score_or


def _read_json(path: Path):
    compressed = path.suffix.lower() == ".gz"
    name = path.with_suffix("") if compressed else path
    with (gzip.open if compressed else open)(path, "rt", encoding="utf-8") as stream:
        if name.suffix.lower() == ".jsonl":
            return [json.loads(line) for line in stream if line.strip()]
        return json.load(stream)


def _write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Score EOVT OR and IC evidence.")
    sub = parser.add_subparsers(dest="task", required=True)

    or_parser = sub.add_parser("or", help="score a JSON list of synchronized OR records")
    or_parser.add_argument("input", type=Path)
    or_parser.add_argument("--native-result", type=Path,
                           help="Read the event ID and native endpoint from a result JSON")
    or_parser.add_argument("--projection-source", choices=("rendered", "reconstructed"),
                           help="Record how the supplied complete target projection was obtained")
    or_parser.add_argument("--output", type=Path)

    ic_parser = sub.add_parser("ic", help="score one IC event JSON object")
    ic_parser.add_argument("input", type=Path)
    ic_parser.add_argument("--output", type=Path)

    args = parser.parse_args()
    native_path = getattr(args, "native_result", None)
    if args.output and args.output.resolve() in {p.resolve() for p in (args.input, native_path) if p}:
        parser.error("output must not overwrite input evidence")
    payload = _read_json(args.input)
    context = payload if isinstance(payload, dict) else {}
    if args.task == "or":
        if isinstance(payload, dict):
            payload = payload.get("records", payload.get("frames", payload))
        if not isinstance(payload, list):
            raise SystemExit("OR input must be a JSON list or an object containing records/frames")
        if any(not isinstance(row, dict) for row in payload):
            parser.error("OR frames must be objects")
        if native_path:
            metadata = _read_json(native_path)
            if not isinstance(metadata, dict) or not isinstance(metadata.get("native"), dict):
                parser.error("--native-result requires a native object")
            if "native" in context and context["native"] != metadata["native"]:
                parser.error("conflicting native metadata")
            context = {**metadata, **context}
        ids = {r[k] for r in [context, *payload] for k in ("event_id", "episode_id")
               if r.get(k) is not None}
        if native_path:
            ids.update(metadata[k] for k in ("event_id", "episode_id") if metadata.get(k) is not None)
        if len(ids) > 1:
            parser.error("conflicting OR event IDs")
        native = context.get("native")
        if native_path and native.get("step") is None:
            parser.error("--native-result requires a native terminal step")
        result = score_or(payload, native=native)
        if args.projection_source:
            result["projection_source"] = args.projection_source
        episode_id = context.get("episode_id", context.get("event_id"))
        if episode_id is None and payload:
            episode_id = payload[0].get("episode_id", payload[0].get("event_id"))
    else:
        if not isinstance(payload, dict):
            raise SystemExit("IC input must be a JSON object with same and similar trials")
        result = score_ic(payload)
        episode_id = payload.get("episode_id", payload.get("event_id"))
        if episode_id is None:
            episode_id = payload.get("same", {}).get("records", [{}])[0].get("episode_id")
    if episode_id:
        result["episode_id"] = episode_id
    first = payload[0] if args.task == "or" and payload else {}
    # Preserve supplied grouping evidence; never invent a layout from an
    # arbitrary event ID or use an episode as an independent bootstrap unit.
    for field in ("layout", "layout_id", "scene_category", "source_episode_id"):
        value = context.get(field, first.get(field))
        if value is not None:
            result[field] = value
    if isinstance(context.get("eovt_task"), dict):
        result["eovt_task"] = context["eovt_task"]
    result["task"] = args.task
    if args.output:
        _write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
