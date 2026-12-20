"""The agent loop: reproduce -> locate -> patch -> verify."""

from __future__ import annotations

from .config import Settings
from .llm import LLMClient
from .models import AgentReport, Issue, StepRecord
from .tools import ToolError, WorkspaceTools

MAX_CONTEXT_FILES = 8
MAX_CONTEXT_CHARS = 30000


class BugFixAgent:
    def __init__(self, tools: WorkspaceTools, client: LLMClient,
                 settings: Settings) -> None:
        self.tools = tools
        self.client = client
        self.settings = settings

    def _gather_context(self) -> str:
        parts: list[str] = []
        total = 0
        for relative in self.tools.list_files()[:MAX_CONTEXT_FILES]:
            try:
                content = self.tools.read_file(relative)
            except ToolError:
                continue
            chunk = f"--- {relative} ---\n{content}\n"
            if total + len(chunk) > MAX_CONTEXT_CHARS:
                break
            parts.append(chunk)
            total += len(chunk)
        return "\n".join(parts)

    def run(self, issue: Issue) -> AgentReport:
        report = AgentReport(issue=issue, success=False)

        result = self.tools.run_tests(
            self.settings.test_command, self.settings.test_timeout_seconds)
        report.steps.append(StepRecord(
            step=0, action="reproduce",
            detail="tests already pass" if result.passed else "failure reproduced",
            tests_passed=result.passed))
        if result.passed:
            report.success = True
            report.final_tests = result
            return report

        for step in range(1, self.settings.max_steps + 1):
            context = self._gather_context()
            try:
                patch = self.client.propose_patch(issue, result.output_tail, context)
                self.tools.apply_patch(patch)
            except (ToolError, ValueError, RuntimeError) as exc:
                report.steps.append(StepRecord(
                    step=step, action="patch_failed", detail=str(exc)))
                break

            result = self.tools.run_tests(
                self.settings.test_command, self.settings.test_timeout_seconds)
            report.steps.append(StepRecord(
                step=step, action="patch_and_verify",
                detail=patch.rationale, patch=patch,
                tests_passed=result.passed))
            if result.passed:
                report.success = True
                break

        report.final_tests = result
        return report
