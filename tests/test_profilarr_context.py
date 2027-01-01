import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HOOK = Path(__file__).resolve().parents[1] / "repos/profilarr/.agents/hooks/compaction_alert.py"


class ContextHookTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.payload = {"cwd": directory.name, "session_id": "s1", "state_dir": str(self.root / "state")}

    def invoke(self, payload, *args):
        result = subprocess.run(
            [sys.executable, "-B", str(HOOK), *args],
            input=json.dumps(payload), capture_output=True, text=True, check=True,
        )
        return json.loads(result.stdout)

    def portable(self, **metrics):
        return self.invoke({**self.payload, **metrics}, "--portable")["messages"]

    def test_tiers_are_one_shot_per_session(self):
        self.assertEqual(self.portable(context_tokens=199_999), [])
        self.assertIn("200k", self.portable(context_tokens=200_000)[0])
        self.assertEqual(self.portable(context_tokens=299_999), [])
        self.assertIn("300k", self.portable(context_tokens=300_000)[0])
        self.assertEqual(self.portable(context_tokens=301_000), [])
        self.assertIn("200k", self.portable(session_id="s2", context_tokens=200_000)[0])

    def test_checkpoint_rehydrates_once_and_resets_tier(self):
        (self.root / ".notes").mkdir()
        (self.root / ".notes/TODO.md").write_text("Resume the ticket")
        self.portable(context_tokens=300_000)
        messages = self.portable(checkpoints=1, context_tokens=300_000)
        self.assertEqual(len(messages), 1)
        self.assertIn("[COMPACTED]", messages[0])
        self.assertIn("Resume the ticket", messages[0])
        self.assertIn("200k", self.portable(context_tokens=200_000)[0])
        self.assertEqual(self.portable(checkpoints=1), [])

    def test_spikes_require_all_metrics_and_explicit_non_delegation(self):
        self.assertEqual(self.portable(turn=1, turn_delta=35_000), [])
        self.assertEqual(self.portable(turn=1, turn_delta=35_000, delegated=True), [])
        self.assertEqual(self.portable(turn=2, turn_delta=34_999, delegated=False), [])
        spike = dict(turn=3, turn_delta=35_000, delegated=False)
        message = self.portable(**spike)[0]
        self.assertIn("35k", message)
        self.assertNotIn("invoke_subagent", message)
        self.assertIn("200k", self.portable(context_tokens=200_000)[0])
        self.assertEqual(self.portable(**spike), [])

    def test_missing_identity_or_metrics_is_silent(self):
        self.assertEqual(self.portable(), [])
        self.assertEqual(self.portable(session_id=None, context_tokens=300_000), [])
        self.assertEqual(self.portable(state_dir="", context_tokens=300_000), [])
        self.assertEqual(self.portable(context_tokens="300000", checkpoints=True), [])
        self.assertEqual(self.portable(turn=1, turn_delta=35_000, delegated=0), [])

    def test_legacy_transcript_and_output(self):
        transcript = self.root / "transcript"
        records = [
            {"type": "USER_INPUT"},
            {"type": "PLANNER_RESPONSE", "input_tokens": 100_000, "cache_read_tokens": 100_000},
        ]
        transcript.write_text("\n".join(map(json.dumps, records)))
        payload = {
            "conversationId": "legacy",
            "transcriptPath": str(transcript),
            "artifactDirectoryPath": str(self.root),
        }
        self.assertEqual(self.invoke(dict(payload, invocationNum=1)), {})
        step = self.invoke(payload)["injectSteps"][0]["systemMessage"]
        self.assertIn("200k", step["systemMessage"])
        self.assertIn("200k", step["metadata"]["user_markdown"])
        self.assertEqual(self.invoke(payload), {})


if __name__ == "__main__":
    unittest.main()
