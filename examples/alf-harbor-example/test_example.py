"""Focused tests for the example importer, not an ALF conformance suite."""
from copy import deepcopy
from pathlib import Path
import json
import shutil
import tempfile
import unittest

from import_trial import HERE, build, digest, locate, verdict


class ExampleTests(unittest.TestCase):
    native = HERE / "captured"

    def setUp(self):
        self.trial = json.loads((self.native / "result.json").read_bytes())
        self.trajectory = json.loads((self.native / "agent/trajectory.json").read_bytes())
        self.judged = "sha256:" + (self.native / "verifier/graded-output.sha256").read_text().strip()

    def test_captured_trial_rebuilds_exactly(self):
        docs, decision, target, answer = build(self.native)
        self.assertEqual((decision, target, answer),
                         ("pass", "trajectory=support-demo/step=4", "SHIPPED; STANDARD"))
        for name, contents in docs.items():
            self.assertEqual(contents, (HERE / "alf" / name).read_bytes(), name)
        entry = json.loads(docs["entry-result.json"])
        self.assertEqual(entry["payload"]["digest"], digest(docs["payload-result.json"]))
        artifact = json.loads(docs["payload-artifact.json"])
        for member in artifact["members"]:
            raw = (self.native / member["path"]).read_bytes()
            self.assertEqual(member["size"], len(raw), member["path"])
            self.assertEqual(member["digest"], digest(raw), member["path"])
        self.assertEqual(entry["links"][1]["basis"], "content_digest")
        self.assertEqual(entry["links"][1]["target"]["digest"],
                         digest((self.native / "agent/trajectory.json").read_bytes()))

    def test_zero_is_fail(self):
        self.trial["verifier_result"]["rewards"]["answer_exact_match"] = 0
        self.assertEqual(verdict(self.trial), ("fail", {"answer_exact_match": 0}))

    def test_invalid_reward_is_inconclusive_even_when_numeric(self):
        self.trial["reward_valid"] = False
        self.assertEqual(verdict(self.trial), ("inconclusive", {}))

    def test_absent_metric_is_inconclusive(self):
        self.trial["verifier_result"]["rewards"] = {}
        self.assertEqual(verdict(self.trial), ("inconclusive", {}))

    def test_wrong_session_does_not_resolve(self):
        self.trajectory["session_id"] = "some-other-trial"
        with self.assertRaisesRegex(ValueError, "session_id"):
            locate(self.trial, self.trajectory, self.judged)

    def test_ambiguous_answer_does_not_resolve(self):
        duplicate = deepcopy(self.trajectory["steps"][-1])
        duplicate["step_id"] += 1
        self.trajectory["steps"].append(duplicate)
        with self.assertRaisesRegex(ValueError, "got 2"):
            locate(self.trial, self.trajectory, self.judged)

    def test_changed_answer_does_not_resolve(self):
        self.trajectory["steps"][-1]["message"] += "\n"
        with self.assertRaisesRegex(ValueError, "got 0"):
            locate(self.trial, self.trajectory, self.judged)

    def test_conflicting_reward_sources_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            trial = Path(work) / "trial"
            shutil.copytree(self.native, trial)
            (trial / "verifier/reward.json").write_text('{"answer_exact_match": 0}')
            with self.assertRaisesRegex(ValueError, "rewards disagree"):
                build(trial)


if __name__ == "__main__":
    unittest.main()
