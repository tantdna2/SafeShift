"""Synthetic custody and chronology failures; never read real images or GT."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch, MagicMock
from safeshift.data.saved_reports import json_bytes, sha256
from safeshift.evaluation.ct1_pilot import blind_packet
from safeshift.evaluation.ct1_review_gate import verify_gate
from test_ct1_science import fixture


def gate_fixture():
    plan, _, decoded, seal, runs = fixture()
    runs_sha = sha256(json_bytes(runs))
    packet, tokens = blind_packet(decoded, b"z" * 32, seal, runs_sha)
    packet_sha = sha256(json_bytes(packet))
    images = {"phase": "IMAGE_ONLY_BEFORE_MODEL_CLAIMS", "reviewer_kind": "AI_NOT_HUMAN_EXPERT",
              "cases": [dict(r, viewed_original=True, view_tool="synthetic test only",
                             viewed_utc="2026-12-01 00:00:00 UTC", visual_level=None,
                             rationale="Synthetic unknown context") for r in plan["cases"]]}
    claims = {"packet_sha256": packet_sha, "cases": [
        {"review_id": r["review_id"], "basis": "UNVERIFIABLE", "visual_level": None,
         "evidence": []} for r in packet["cases"]]}
    notes = {"packet_sha256": packet_sha, "cases": [
        {"review_id": r["review_id"], "rationale": "Synthetic lack of visible context"}
        for r in packet["cases"]]}
    artifacts = {"codex_images": images, "hydrogen_images": images, "codex_claims": claims,
                 "hydrogen_claims": claims, "adjudication": claims, "codex_notes": notes,
                 "hydrogen_notes": notes, "adjudication_notes": notes}
    raw = {k: json_bytes(v) for k, v in artifacts.items()}
    gate = {"schema": "ct1-ai-review-pre-gt-v1", "phase": "BOTH_AI_FORMS_AND_ADJUDICATION_LOCKED",
            "reviewer_kind": "AI_NOT_HUMAN_EXPERT", "plan_sha256": seal, "runs_sha256": runs_sha,
            "packet_sha256": packet_sha, "artifacts": {k: {"sha256": sha256(v)} for k, v in raw.items()},
            "chronology": {"codex_image_lock_utc": "2026-12-01T00:01:00Z",
                           "hydrogen_image_lock_utc": "2026-12-01T00:02:00Z",
                           "claims_release_utc": "2026-12-01T00:03:00Z",
                           "codex_claims_lock_utc": "2026-12-01T00:04:00Z",
                           "hydrogen_claims_lock_utc": "2026-12-01T00:05:00Z",
                           "adjudication_lock_utc": "2026-12-01T00:06:00Z"}}
    return gate, raw, plan, packet, tokens, seal, runs_sha


class ReviewGateTest(unittest.TestCase):
    def check(self, x):
        gate, raw, plan, packet, tokens, seal, runs_sha = x
        return verify_gate(gate, raw, plan, packet, tokens, plan_sha256=seal, runs_sha256=runs_sha)

    def test_complete_local_chronology_with_nulls(self):
        result = self.check(gate_fixture())
        self.assertEqual(result["reviewed_image_count_per_AI"], 4)
        self.assertFalse(result["human_expert_review"])
        self.assertFalse(result["OS_enforced_blinding"])

    def test_claims_released_before_second_image_lock_rejected(self):
        x = gate_fixture()
        x[0]["chronology"]["claims_release_utc"] = "2026-12-01T00:01:30Z"
        with self.assertRaisesRegex(ValueError, "chronology"):
            self.check(x)

    def test_resealed_visual_revision_after_claims_rejected(self):
        x = gate_fixture()
        from safeshift.data.saved_reports import strict_json
        form = strict_json(x[1]["codex_claims"])
        form["cases"][0]["visual_level"] = "Level01"
        x[1]["codex_claims"] = json_bytes(form)
        x[0]["artifacts"]["codex_claims"]["sha256"] = sha256(x[1]["codex_claims"])
        with self.assertRaisesRegex(ValueError, "visual level changed"):
            self.check(x)

    def test_changed_missing_and_incomplete_artifacts_rejected(self):
        x = gate_fixture()
        x[1]["adjudication_notes"] += b" "
        with self.assertRaisesRegex(ValueError, "artifact changed"):
            self.check(x)
        x = gate_fixture()
        del x[1]["hydrogen_claims"]
        with self.assertRaisesRegex(ValueError, "all independent"):
            self.check(x)
        x = gate_fixture()
        from safeshift.data.saved_reports import strict_json
        form = strict_json(x[1]["adjudication"])
        form["cases"].pop()
        x[1]["adjudication"] = json_bytes(form)
        x[0]["artifacts"]["adjudication"]["sha256"] = sha256(x[1]["adjudication"])
        with self.assertRaisesRegex(ValueError, "incomplete adjudication"):
            self.check(x)

    def test_missing_view_and_post_lock_view_rejected(self):
        from safeshift.data.saved_reports import strict_json
        for field, value in (("viewed_original", False), ("viewed_utc", "2026-12-01T00:10:00Z")):
            x = gate_fixture()
            form = strict_json(x[1]["codex_images"])
            form["cases"][0][field] = value
            x[1]["codex_images"] = json_bytes(form)
            x[0]["artifacts"]["codex_images"]["sha256"] = sha256(x[1]["codex_images"])
            with self.assertRaises(ValueError):
                self.check(x)

    def test_resealed_blank_independent_rationale_rejected(self):
        from safeshift.data.saved_reports import strict_json
        for role in ('codex_notes', 'hydrogen_notes'):
            x = gate_fixture()
            form = strict_json(x[1][role])
            form['cases'][0]['rationale'] = '   '
            x[1][role] = json_bytes(form)
            x[0]['artifacts'][role]['sha256'] = sha256(x[1][role])
            with self.assertRaisesRegex(ValueError, 'independent claim rationale'):
                self.check(x)

    def test_scoring_cli_never_reads_truth_before_successful_gate(self):
        from scripts import score_ct1_science as cli
        gate, artifacts, plan, packet, tokens, seal, runs_sha = gate_fixture()
        _, _, decoded, _, runs = fixture()
        base = Path.cwd().resolve()
        args = SimpleNamespace(plan=base/'plan', archive=base/'archive', exclusions=base/'exclusions',
                               review_key=base/'key', review_gate=base/'gate', review_root=base,
                               truth=base/'TRUTH_MUST_NOT_OPEN', output=base/'nonexistent-science-output')
        by_path = {args.plan:json_bytes(plan), args.archive:b'synthetic archive',
                   args.exclusions:b'[]', args.review_key:b'z'*32}
        for role, ref in gate['artifacts'].items():
            ref['path'] = role+'.json'
            by_path[base/ref['path']] = artifacts[role]
        by_path[args.review_gate] = json_bytes(gate)
        reads=[]
        def read(path, limit):
            reads.append(path)
            if path == args.truth:
                raise AssertionError('truth read only after gate')
            return by_path[path]
        archive=MagicMock()
        archive.__enter__.return_value.read.return_value=json_bytes(runs)
        with patch.object(cli,'bounded',side_effect=read), patch.object(cli,'PLAN_SHA256',seal), \
             patch.object(cli,'ZIP_SHA256',sha256(b'synthetic archive')), \
             patch.object(cli,'verify_archive'), patch.object(cli,'ZipFile',return_value=archive), \
             patch.object(cli,'replay',return_value=decoded), \
             patch.object(cli,'verify_gate',side_effect=ValueError('gate deliberately denied')):
            with self.assertRaisesRegex(ValueError,'gate deliberately denied'):
                cli.run(args)
        self.assertNotIn(args.truth, reads)
        reads.clear()
        def read_after_gate(path, limit):
            reads.append(path)
            return b'{"cases":[]}' if path == args.truth else by_path[path]
        with patch.object(cli,'bounded',side_effect=read_after_gate), patch.object(cli,'PLAN_SHA256',seal), \
             patch.object(cli,'ZIP_SHA256',sha256(b'synthetic archive')), \
             patch.object(cli,'verify_archive'), patch.object(cli,'ZipFile',return_value=archive), \
             patch.object(cli,'replay',return_value=decoded), patch.object(cli,'verify_gate',return_value={}):
            with self.assertRaisesRegex(ValueError,'exact original48 GT seal'):
                cli.run(args)
        self.assertEqual(reads[-1], args.truth)


if __name__ == "__main__":
    unittest.main()
