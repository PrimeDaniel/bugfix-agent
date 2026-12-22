"""Seeded-bug evaluation harness.

Each case is a small repo with a known bug and a failing test. With the
scripted client this measures the harness itself (loop, tools, reporting);
point it at a real provider to measure the model. The pass rate is the
number that belongs in the README.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from bugfix_agent.agent import BugFixAgent
from bugfix_agent.config import Settings
from bugfix_agent.llm import ScriptedClient
from bugfix_agent.models import Issue, PatchProposal
from bugfix_agent.tools import WorkspaceTools

CASES_DIR = Path(__file__).parent / "cases"


def run_case(case_dir: Path) -> bool:
    spec = json.loads((case_dir / "case.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp) / "repo"
        shutil.copytree(case_dir / "repo", workdir)
        client = ScriptedClient([PatchProposal(**spec["scripted_patch"])])
        agent = BugFixAgent(WorkspaceTools(workdir), client, Settings())
        report = agent.run(Issue(title=spec["issue"]))
        return report.success


def main() -> int:
    if importlib.util.find_spec("pytest") is None:
        print(
            "pytest is not installed in this Python environment, and the eval "
            "cases run their tests with it.\n"
            'Install the dev dependencies first:  pip install -e ".[dev]"',
            file=sys.stderr,
        )
        return 2
    cases = sorted(p for p in CASES_DIR.iterdir() if p.is_dir())
    results = {case.name: run_case(case) for case in cases}
    for name, passed in results.items():
        print(f"{'PASS' if passed else 'FAIL'}  {name}")
    passed = sum(results.values())
    print(f"\n{passed}/{len(results)} passed ({passed / len(results):.0%})")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
