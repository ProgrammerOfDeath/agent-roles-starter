"""End-to-end tests against disposable projects. No Claude session required."""
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


KIT = Path(__file__).resolve().parents[1]
CLI = KIT / ".team-kit/team.py"
TEAM = KIT / ".team-kit/team.json"
SKILL = KIT / ".team-kit/skill.json"


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "demo project"
        self.root.mkdir()
        self.qa = self.root / ".claude/agents/qa-tester.md"
        self.skill = self.root / ".claude/skills/blank-title-check/SKILL.md"

    def snapshot(self):
        return {p.relative_to(self.root): p.readlink() if p.is_symlink()
                else p.read_bytes() if p.is_file() else None
                for p in self.root.rglob("*")}

    def invoke(self, command, source, approval=None, *, reject=False):
        before = self.snapshot()
        args = [sys.executable, "-B", str(CLI), "--root", str(self.root),
                command, str(source)]
        if approval is not None:
            args.extend(["--approve", approval])
        result = subprocess.run(args, cwd=self.base, capture_output=True,
                                text=True, timeout=15)
        details = result.stdout + result.stderr
        if reject or approval is None:
            self.assertEqual(before, self.snapshot(), details)
        if reject:
            self.assertNotEqual(result.returncode, 0, details)
            self.assertNotIn("Traceback", details)
        else:
            self.assertEqual(result.returncode, 0, details)
        return result.stdout

    def plan(self, command, source):
        output = self.invoke(command, source)
        matches = re.findall(r"^PLAN ([0-9a-f]{64})$", output, re.MULTILINE)
        self.assertEqual(len(matches), 1, output)
        return matches[0]

    def apply(self, command="setup", source=TEAM):
        self.invoke(command, source, self.plan(command, source))

    def variant(self, source, **changes):
        data = json.loads(source.read_text(encoding="utf-8"))
        data.update(changes)
        path = self.base / source.name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_dry_run_and_idempotence(self):
        self.apply()
        for role in json.loads(TEAM.read_text(encoding="utf-8"))["roles"]:
            self.assertTrue((self.qa.parent / f"{role}.md").is_file())
        self.assertIn("NO CHANGES", self.invoke("setup", TEAM).splitlines())
        self.apply("factory", SKILL)
        self.assertTrue(self.skill.is_file())
        qa = self.qa.read_text(encoding="utf-8")
        self.assertIn("skills:", qa)
        self.assertIn("blank-title-check", qa)
        self.assertIn("NO CHANGES", self.invoke("factory", SKILL).splitlines())

    def test_stale_approval(self):
        path = self.variant(TEAM)
        token = self.plan("setup", path)
        self.variant(TEAM, goal="Review a fictional offline catalogue.")
        self.assertNotEqual(token, self.plan("setup", path))
        self.invoke("setup", path, token, reject=True)

    def test_foreign_agent(self):
        self.qa.parent.mkdir(parents=True)
        self.qa.write_text("User-owned agent", encoding="utf-8")
        self.invoke("setup", TEAM, reject=True)

    def test_manual_edit_after_plan(self):
        self.apply()
        token = self.plan("factory", SKILL)
        with self.qa.open("a", encoding="utf-8") as handle:
            handle.write("\nManual note\n")
        self.invoke("factory", SKILL, token, reject=True)
        self.invoke("factory", SKILL, reject=True)

    def test_unknown_role(self):
        self.apply()
        self.invoke("factory", self.variant(SKILL, roles=["unknown-role"]), reject=True)

    def test_tool_escalation(self):
        self.apply()
        tools = json.loads(TEAM.read_text(encoding="utf-8"))["tools"]
        tools["qa-tester"].append("Bash")
        self.invoke("setup", self.variant(TEAM, tools=tools), reject=True)

    def test_foreign_skill(self):
        self.apply()
        self.skill.parent.mkdir(parents=True, exist_ok=True)
        self.skill.write_text("User-owned skill", encoding="utf-8")
        self.invoke("factory", SKILL, reject=True)

    def test_version_two(self):
        self.apply()
        self.apply("factory", SKILL)
        old = self.skill.read_bytes()
        extra = "Check a tab-only title separately."
        steps = json.loads(SKILL.read_text(encoding="utf-8"))["steps"]
        v2 = self.variant(SKILL, version=2, steps=steps + [extra],
                          change="Include a tab-only example.")
        self.apply("factory", v2)
        self.assertNotEqual(old, self.skill.read_bytes())
        self.assertIn(extra, self.skill.read_text(encoding="utf-8"))
        self.assertIn("NO CHANGES", self.invoke("factory", v2).splitlines())

    def test_symlink_escape(self):
        outside = self.base / "outside"
        outside.mkdir()
        try:
            (self.root / ".claude").symlink_to(outside, target_is_directory=True)
        except (NotImplementedError, OSError) as exc:
            self.skipTest(str(exc))
        self.invoke("setup", TEAM, reject=True)
        self.assertEqual([], list(outside.iterdir()))


if __name__ == "__main__":
    unittest.main()
