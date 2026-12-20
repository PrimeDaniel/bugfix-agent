"""Core data models shared across the agent."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Issue:
    """A bug report the agent should fix."""

    title: str
    body: str = ""


@dataclass
class PatchProposal:
    """One precise edit proposed by the model.

    The edit is applied only if ``old_snippet`` appears exactly once in the
    target file, which keeps patches reviewable and prevents fuzzy edits.
    """

    path: str
    old_snippet: str
    new_snippet: str
    rationale: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "PatchProposal":
        missing = [k for k in ("path", "old_snippet", "new_snippet") if k not in data]
        if missing:
            raise ValueError(f"patch proposal missing fields: {', '.join(missing)}")
        return cls(
            path=str(data["path"]),
            old_snippet=str(data["old_snippet"]),
            new_snippet=str(data["new_snippet"]),
            rationale=str(data.get("rationale", "")),
        )


@dataclass
class TestResult:
    command: str
    returncode: int
    stdout: str
    stderr: str
    duration_seconds: float

    @property
    def passed(self) -> bool:
        return self.returncode == 0

    @property
    def output_tail(self, limit: int = 4000) -> str:
        """Last chunk of combined output; failures usually live at the end."""
        combined = (self.stdout + "\n" + self.stderr).strip()
        return combined[-limit:]


@dataclass
class StepRecord:
    """One iteration of the agent loop, kept for the final trace."""

    step: int
    action: str
    detail: str = ""
    patch: PatchProposal | None = None
    tests_passed: bool | None = None


@dataclass
class AgentReport:
    issue: Issue
    success: bool
    steps: list[StepRecord] = field(default_factory=list)
    final_tests: TestResult | None = None

    def to_dict(self) -> dict:
        data = asdict(self)
        return data
