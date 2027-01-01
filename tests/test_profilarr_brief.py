"""Exercise the standalone session brief without a provider or real project data."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


BRIEF = Path(__file__).resolve().parents[1] / "repos/profilarr/.agents/scripts/session_brief.py"


class ProfilarrBriefTest(unittest.TestCase):
    def test_brief_from_working_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
            env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
            subprocess.run(
                ["git", "init", "--quiet", "--initial-branch=brief-test"],
                cwd=root, env=env, check=True,
            )
            (root / ".notes/active-ticket").mkdir(parents=True)
            (root / ".notes/TODO.md").write_text("Review the handoff", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs/sync.md").write_text("# Sync rules\nPrivate body\n", encoding="utf-8")

            brief = subprocess.check_output(
                [sys.executable, str(BRIEF)], cwd=root, env=env, text=True,
            )

            self.assertIn("Branch: `brief-test`", brief)
            self.assertIn("Review the handoff", brief)
            self.assertIn(".notes/active-ticket/", brief)
            self.assertIn("`docs/sync.md`: Sync rules", brief)
            self.assertNotIn("Private body", brief)
