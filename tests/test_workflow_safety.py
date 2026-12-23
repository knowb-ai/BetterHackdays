"""The GitHub workflows: pinned actions, least permission, no pasted input."""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from typing import Any, Iterator

import yaml

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
UNTRUSTED = re.compile(r"\$\{\{[^}]*\b(inputs|github\.event|github\.head_ref|github\.ref_name)\b[^}]*\}\}")
MAY_WRITE = {("pages.yml", "deploy")}


class WorkflowSafetyTest(unittest.TestCase):
    def workflows(self) -> Iterator[tuple[str, str, dict[str, Any], list[dict[str, Any]]]]:
        paths = sorted(WORKFLOWS.glob("*.y*ml"))
        self.assertTrue(paths)
        for path in paths:
            text = path.read_text(encoding="utf-8")
            workflow = yaml.safe_load(text)
            steps = [step for job in workflow["jobs"].values() for step in job.get("steps", [])]
            with self.subTest(workflow=path.name):
                yield path.name, text, workflow, steps

    def test_every_action_is_pinned_to_a_commit(self) -> None:
        for _, _, _, steps in self.workflows():
            for step in steps:
                if "uses" in step and not step["uses"].startswith("./"):
                    self.assertRegex(step["uses"], r"@[0-9a-f]{40}$")

    def test_the_default_token_only_reads_and_is_not_left_in_the_checkout(self) -> None:
        for name, _, workflow, steps in self.workflows():
            self.assertEqual(workflow.get("permissions"), {"contents": "read"})
            writers = {(name, job) for job, spec in workflow["jobs"].items() if "write" in str(spec.get("permissions"))}
            self.assertLessEqual(writers, MAY_WRITE)
            for step in steps:
                if step.get("uses", "").startswith("actions/checkout@"):
                    self.assertIs(step.get("with", {}).get("persist-credentials"), False)

    def test_input_never_becomes_shell_text_and_downloads_are_checked(self) -> None:
        for _, text, _, steps in self.workflows():
            self.assertNotIn("pull_request_target", text)
            for step in steps:
                run = step.get("run", "")
                self.assertIsNone(UNTRUSTED.search(run), step.get("name"))
                if "curl" in run:
                    self.assertNotRegex(run.replace("\\\n", " "), r"curl[^\n]*\|")
                    self.assertIn("sha256sum --check", run)


if __name__ == "__main__":
    unittest.main()
