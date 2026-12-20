import pytest

from bugfix_agent.models import PatchProposal
from bugfix_agent.tools import ToolError, WorkspaceTools


@pytest.fixture()
def repo(tmp_path):
    (tmp_path / "calc.py").write_text("def add(a, b):\n    return a - b\n")
    return WorkspaceTools(tmp_path)


def test_read_and_list(repo):
    assert repo.list_files() == ["calc.py"]
    assert "return a - b" in repo.read_file("calc.py")


def test_path_traversal_is_refused(repo):
    with pytest.raises(ToolError):
        repo.read_file("../secret.txt")


def test_apply_patch(repo):
    repo.apply_patch(PatchProposal("calc.py", "return a - b", "return a + b"))
    assert "return a + b" in repo.read_file("calc.py")


def test_apply_patch_requires_unique_snippet(repo):
    with pytest.raises(ToolError):
        repo.apply_patch(PatchProposal("calc.py", "a", "a"))
    with pytest.raises(ToolError):
        repo.apply_patch(PatchProposal("calc.py", "missing", "x"))
