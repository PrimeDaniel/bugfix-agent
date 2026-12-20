"""Tools the agent may use, confined to the target repository."""

from __future__ import annotations

import os
import shlex
import subprocess
import time
from pathlib import Path

from .models import PatchProposal, TestResult

SKIP_DIRS = {".git", "__pycache__", ".venv", "node_modules", ".pytest_cache"}
SOURCE_SUFFIXES = {".py", ".js", ".ts", ".java", ".go", ".rb", ".md", ".toml", ".txt"}


class ToolError(Exception):
    """Raised when a tool refuses or fails an operation."""


class WorkspaceTools:
    """Filesystem and test-runner tools rooted at one repository."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise ToolError(f"repository path is not a directory: {self.root}")

    def _resolve(self, relative_path: str) -> Path:
        candidate = (self.root / relative_path).resolve()
        if self.root not in candidate.parents and candidate != self.root:
            raise ToolError(f"path escapes the repository: {relative_path}")
        return candidate

    def list_files(self, limit: int = 200) -> list[str]:
        files: list[str] = []
        for path in sorted(self.root.rglob("*")):
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            if path.is_file() and path.suffix in SOURCE_SUFFIXES:
                files.append(str(path.relative_to(self.root)))
            if len(files) >= limit:
                break
        return files

    def read_file(self, relative_path: str, max_chars: int = 20000) -> str:
        path = self._resolve(relative_path)
        if not path.is_file():
            raise ToolError(f"file not found: {relative_path}")
        return path.read_text(encoding="utf-8", errors="replace")[:max_chars]

    def search_text(self, needle: str, limit: int = 50) -> list[str]:
        """Return ``path:line: text`` matches for a literal string."""
        matches: list[str] = []
        for relative in self.list_files():
            try:
                lines = self.read_file(relative).splitlines()
            except ToolError:
                continue
            for number, line in enumerate(lines, start=1):
                if needle in line:
                    matches.append(f"{relative}:{number}: {line.strip()}")
                    if len(matches) >= limit:
                        return matches
        return matches

    def apply_patch(self, patch: PatchProposal) -> None:
        path = self._resolve(patch.path)
        if not path.is_file():
            raise ToolError(f"cannot patch missing file: {patch.path}")
        content = path.read_text(encoding="utf-8")
        occurrences = content.count(patch.old_snippet)
        if occurrences == 0:
            raise ToolError(f"snippet not found in {patch.path}")
        if occurrences > 1:
            raise ToolError(
                f"snippet appears {occurrences} times in {patch.path}; "
                "a unique snippet is required"
            )
        path.write_text(content.replace(patch.old_snippet, patch.new_snippet, 1),
                        encoding="utf-8")

    def run_tests(self, command: str, timeout_seconds: int = 120) -> TestResult:
        start = time.monotonic()
        try:
            completed = subprocess.run(
                shlex.split(command),
                check=False,
                cwd=self.root,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                # A same-size patch within one second can otherwise be
                # masked by stale .pyc files.
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            )
            return TestResult(
                command=command,
                returncode=completed.returncode,
                stdout=completed.stdout,
                stderr=completed.stderr,
                duration_seconds=time.monotonic() - start,
            )
        except subprocess.TimeoutExpired as exc:
            return TestResult(
                command=command,
                returncode=124,
                stdout=exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or ""),
                stderr=f"test command timed out after {timeout_seconds}s",
                duration_seconds=time.monotonic() - start,
            )
