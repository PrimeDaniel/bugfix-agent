from bugfix_agent.agent import BugFixAgent
from bugfix_agent.config import Settings
from bugfix_agent.llm import ScriptedClient, parse_patch
from bugfix_agent.models import Issue, PatchProposal
from bugfix_agent.tools import WorkspaceTools


def make_repo(tmp_path, buggy=True):
    (tmp_path / "calc.py").write_text(
        "def add(a, b):\n    return a - b\n" if buggy
        else "def add(a, b):\n    return a + b\n")
    (tmp_path / "test_calc.py").write_text(
        "from calc import add\n\n\ndef test_add():\n    assert add(2, 3) == 5\n")
    return WorkspaceTools(tmp_path)


def test_agent_fixes_bug(tmp_path):
    client = ScriptedClient([
        PatchProposal("calc.py", "return a - b", "return a + b", "wrong operator")])
    agent = BugFixAgent(make_repo(tmp_path), client, Settings())
    report = agent.run(Issue(title="add subtracts"))
    assert report.success
    assert report.steps[-1].action == "patch_and_verify"


def test_agent_stops_when_tests_already_pass(tmp_path):
    agent = BugFixAgent(make_repo(tmp_path, buggy=False),
                        ScriptedClient([]), Settings())
    report = agent.run(Issue(title="nothing wrong"))
    assert report.success
    assert len(report.steps) == 1


def test_agent_respects_step_budget(tmp_path):
    client = ScriptedClient([
        PatchProposal("calc.py", "return a - b", "return a * b", "still wrong")])
    agent = BugFixAgent(make_repo(tmp_path), client, Settings(max_steps=1))
    report = agent.run(Issue(title="add subtracts"))
    assert not report.success


def test_parse_patch_from_fenced_json():
    patch = parse_patch(
        '```json\n{"path": "a.py", "old_snippet": "x", "new_snippet": "y"}\n```')
    assert patch.path == "a.py"
    assert patch.new_snippet == "y"
