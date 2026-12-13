"""Offline regression checks for reference cohorts, timing and trace audits."""
from dataclasses import asdict
import gzip
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EVALUATION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EVALUATION))
from audit_route import audit_trace
from compare_ic import compare, read_run
from ic_current import VERSION, identity_assignment
from or_current import score_event
from reporting import stt_cohort, summarize_directory


def frames():
    return [dict(step=i, simulation_time_s=i / 20, image_height=384, image_width=384,
                 target_pixels=0 if 5 <= i < 9 else 6000, collision=False,
                 target_distance_m=2, Q=8000, target_visibility_ratio=0 if 5 <= i < 9 else 0.75)
            for i in range(25)]


class TimingTests(unittest.TestCase):
    def test_published_settings_match_scoring(self):
        from or_current import CFG
        settings = EVALUATION.parent / "configs/evaluation/or_visibility.json"
        self.assertEqual(json.loads(settings.read_bytes()), asdict(CFG))

    def test_confirmation_and_delay_use_simulation_time(self):
        result = score_event(frames())
        self.assertEqual(result["loss_confirmed_step"], 8)
        self.assertEqual(result["reappearance_confirmed_step"], 13)
        self.assertEqual(result["recovery_confirmed_step"], 17)
        self.assertAlmostEqual(result["recovery_delay_s"], 0.6)
        self.assertEqual(result["recovery_delay_steps"], 12)

    def test_native_end_excludes_later_recovery(self):
        result = score_event(frames(), {"step": 13, "success": False})
        self.assertTrue(result["opportunity"])
        self.assertFalse(result["recovered"])
        self.assertEqual(result["rsr"], 0)
        self.assertIs(result["native_success"], False)
        self.assertIsNone(score_event(frames()[:14])["rsr"])

    def test_deadline_uses_loss_onset_even_during_extension(self):
        rows = frames()[:9]
        rows.extend(dict(rows[-1], step=i, simulation_time_s=i / 20) for i in range(9, 90))
        rows.extend(dict(r, step=i, simulation_time_s=i / 20)
                    for i, r in enumerate(frames()[9:], start=90))
        result = score_event(rows)
        self.assertFalse(result["recovered"])
        self.assertEqual(result["window_end_step"], 85)
        self.assertEqual(result["rsr"], 0)

    def test_zero_and_missing_projection_are_distinct(self):
        for q, expected in [(0, 0), (None, None)]:
            rows = frames()
            for row in rows:
                row["Q"] = q
            self.assertEqual(score_event(rows, {"step": 24})["vor"], expected)

    def test_gaps_break_runs_and_duplicate_timestamps_fail(self):
        rows = frames()
        for row in rows[7:]:
            row["simulation_time_s"] += 0.3
        self.assertFalse(score_event(rows)["actual_loss"])
        rows[1]["simulation_time_s"] = 0
        with self.assertRaisesRegex(ValueError, "timestamps"):
            score_event(rows)

    def test_conflicting_native_metadata_and_pixels(self):
        rows = frames()
        rows[13]["env_episode_over"] = True
        with self.assertRaisesRegex(ValueError, "endpoints"):
            score_event(rows, {"step": 14})
        rows[0]["P"] = 0
        with self.assertRaisesRegex(ValueError, "disagree"):
            score_event(rows)

    def test_native_bounds_and_protocol_separation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root / "a.json", root / "b.json"
            a.write_text(json.dumps(score_event(frames(), {"step": 24, "success": True})))
            b.write_text(json.dumps(score_event(frames())))
            summary = summarize_directory(root, "or", 0)["summary"]
            self.assertIsNone(summary["native_sr_pct"])
            self.assertEqual(summary["native_sr_bounds_pct"], [50, 100])
            self.assertAlmostEqual(summary["mrt_s"], 0.6)
            self.assertEqual(summary["mrs"], 12)
            b.write_text(json.dumps(dict(score_event(frames()), protocol_version="incompatible")))
            with self.assertRaisesRegex(ValueError, "mixed"):
                summarize_directory(root, "or", 0, allow_legacy=True)

    def test_compressed_cli_and_native_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, meta = Path(tmp) / "frames.jsonl.gz", Path(tmp) / "result.json"
            with gzip.open(source, "wt") as stream:
                for row in frames():
                    stream.write(json.dumps(row) + "\n")
            meta.write_text(json.dumps(dict(event_id="case", native=dict(step=8, success=0))))
            output = subprocess.check_output([sys.executable, str(EVALUATION / "score_or_ic.py"),
                                              "or", str(source),
                                              "--native-result", str(meta)])
            result = json.loads(output)
            self.assertEqual(result["episode_id"], "case")
            self.assertEqual(result["native_end_index"], 8)
            self.assertFalse(result["recovered"])


class CohortTests(unittest.TestCase):
    def test_marked_includes_complete_transient_and_occluded_episodes(self):
        universe, marked = stt_cohort("marked")
        clear = stt_cohort("clear")[1]
        self.assertEqual(marked, stt_cohort("transient")[1] | stt_cohort("occluded")[1])
        self.assertEqual(universe - marked, clear)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for key, value in [(min(marked), 0), (min(clear), 1)]:
                (root / (key + ".json")).write_text(json.dumps(dict(
                    episode_id=key, success=value, following_rate=0.5, collision=0)))
            report = summarize_directory(root, "stt", 0, stt_subset="marked")["summary"]
            self.assertEqual(report["sr"], 0)
            self.assertEqual(report["episodes"], 1)
            self.assertEqual(set(report["missing_episode_ids"]), marked - {min(marked)})

    def test_common_set_depends_on_participants(self):
        a, b = (("t", "a", "b", "c"), 1), (("t", "a", "b", "c"), 3)
        runs = {"one": {"x": a, "y": b}, "two": {"x": b, "y": None}}
        report = compare(runs)
        self.assertEqual(report["common_event_ids"], ["x"])
        self.assertEqual(report["runs"]["one"]["own"]["similar_trials"], 6)
        self.assertEqual(report["runs"]["one"]["common"]["follow_original"], 1)
        runs["three"] = {"x": None, "y": a}
        self.assertIsNone(compare(runs)["runs"]["one"]["common"]["retention_pct"])

    def test_mismatched_identity_order_or_coverage_fails(self):
        a = (("t", "a", "b", "c"), 1)
        with self.assertRaisesRegex(ValueError, "ordered"):
            compare({"one": {"x": a}, "two": {"x": (("t", "b", "a", "c"), 1)}})
        with self.assertRaisesRegex(ValueError, "event set"):
            compare({"one": {"x": a}, "two": {"y": a}})

    def test_old_ic_evidence_requires_bound_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "event_evidence"
            folder.mkdir()
            source = folder / "ic_event.json"
            payload = dict(episode_id="event", same=dict(actor_name="target"),
                           similar=[dict(candidate_id=k) for k in ("a", "b", "c")])
            source.write_text(json.dumps(payload))
            data = dict(identity_evaluator_version=VERSION, episode_id="event", same_success=True,
                        evidence=str(source.relative_to(root)),
                        evidence_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                        similar_results=[dict(behavior_label="failure")] * 3)
            (root / "event.json").write_text(json.dumps(data))
            self.assertEqual(read_run(root)["event"], (("target", "a", "b", "c"), 0))
            source.write_text("{}")
            with self.assertRaisesRegex(ValueError, "checksum"):
                read_run(root)
            payload["similar"][0]["candidate_id"] = "target"
            with self.assertRaisesRegex(ValueError, "distinct"):
                identity_assignment(payload)


class RouteTests(unittest.TestCase):
    route = [[[0, 0, 0], [1, 0, 0]], [[1, 0, 0], [1, 0, 1]]]
    rows = [dict(actual=p, arc_length_3d_m=i, vertex_hits=i, route_finished=i == 2)
            for i, p in enumerate([[0, 0, 0], [1, 0, 0], [1, 0, 1]])]

    def test_valid_prefix_is_separate_from_completion(self):
        prefix = audit_trace(self.route, self.rows[:2])
        self.assertTrue(prefix["independent_prefix_valid"])
        self.assertFalse(prefix["independent_complete"])
        self.assertTrue(audit_trace(self.route, self.rows)["independent_complete"])

    def test_skipped_vertex_or_bad_y_fails(self):
        with self.assertRaisesRegex(ValueError, "skipped"):
            audit_trace(self.route, self.rows[::2])
        with self.assertRaisesRegex(ValueError, "deviation"):
            audit_trace(self.route, [self.rows[0], dict(self.rows[1], actual=[1, 1, 0])])

    def test_wrong_start_and_false_completion_fail(self):
        for row in [self.rows[1], dict(self.rows[0], route_finished=True),
                    dict(self.rows[0], actual=[0, float("nan"), 0])]:
            with self.assertRaises(ValueError):
                audit_trace(self.route, [row])
