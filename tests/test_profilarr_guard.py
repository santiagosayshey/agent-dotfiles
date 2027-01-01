import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


GUARD = Path(__file__).resolve().parents[1] / "repos/profilarr/.agents/hooks/guard_commands.py"


class GuardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.main = self.root / "protected repo"
        self.work = self.root / "work"
        for repo, branch in [(self.main, "main"), (self.work, "fix/test")]:
            subprocess.run(["git", "init", "-q", "-b", branch, repo], check=True)

    def check(self, decision, *args, data="", cwd=None):
        result = subprocess.run(
            [sys.executable, GUARD, *args], cwd=cwd or self.work,
            input=data, capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(result.stderr, "")
        code = {"allow": 0, "ask": 1, "force_ask": 1, "deny": 2}[decision] if args else 0
        self.assertEqual(result.returncode, code, result.stdout)
        output = json.loads(result.stdout)
        self.assertEqual(set(output), {"decision", "reason"})
        self.assertIsInstance(output["reason"], str)
        self.assertEqual(output["decision"], decision, output)

    def test_generic_and_legacy_policy(self):
        for command, elevated, decision in [
            ("git status", True, "allow"),
            ("pnpm test", False, "allow"),
            ("pnpm test", True, "ask"),
            ("git status && git diff", True, "deny"),
            ("git reset --hard", False, "force_ask"),
            ("git push", False, "force_ask"),
            ("git push --force origin develop", False, "deny"),
            ("gh pr merge 1", False, "force_ask"),
            ("gh api issues -X POST", False, "force_ask"),
            ("pnpm add example", False, "force_ask"),
            ("pnpm release:dry", False, "allow"),
            ("pnpm run release", False, "deny"),
        ]:
            with self.subTest(command=command, elevated=elevated):
                self.check(decision, data=json.dumps({
                    "command": command, "cwd": str(self.work), "elevated": elevated,
                }))
                self.check(decision, data=json.dumps({
                    "toolCall": {"args": {"CommandLine": command, "BypassSandbox": elevated}},
                    "workspacePaths": [str(self.work)],
                }))

    def test_invalid_input_asks(self):
        for data in ["", "{", "[]", "null", "{}", '{"toolCall":[]}',
                     '{"toolCall":{"args":{}}}', '{"command":42}', '{"command":"  "}']:
            with self.subTest(data=data):
                self.check("ask", data=data)
        payload = {"command": "git status", "cwd": str(self.work), "elevated": False}
        for override in [{"cwd": "missing"}, {"cwd": None}, {"command": []},
                         {"elevated": "false"}, {"command": "  "}]:
            with self.subTest(override=override):
                self.check("ask", data=json.dumps(payload | override))

    def test_cli_exit_codes_and_no_execution(self):
        self.check("allow", "--check", "touch marker")
        self.assertFalse((self.work / "marker").exists())
        self.check("ask", "--elevated", "--check", "touch marker")
        self.check("force_ask", "--check", "git push")
        self.check("deny", "--check", "pnpm release")
        self.check("ask", "--check", "")

    def test_commit_uses_input_directory(self):
        self.check("deny", "--check", "git commit", cwd=self.main)
        self.check("allow", "--check", "git commit")
        self.check("deny", data=json.dumps({
            "command": "git commit", "cwd": str(self.main), "elevated": False,
        }))
        self.check("deny", data=json.dumps({
            "toolCall": {"args": {"CommandLine": "git commit"}},
            "workspacePaths": [str(self.main)],
        }))

    def test_git_directory_overrides(self):
        self.check("deny", "--check", "git -C '../protected repo' commit -m test")
        self.check("deny", "--check", "git -C .. -C 'protected repo' commit")
        self.check("allow", "--check", "git -C ../work commit", cwd=self.main)
        self.check("ask", "--check", "git -C missing commit")
        self.check("force_ask", "--check", "git -C . push")
        self.check("deny", "--check", "git -C . push --force origin main")
        self.check("force_ask", "--check", "git -C . reset --hard")


if __name__ == "__main__":
    unittest.main()
