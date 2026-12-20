"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import sys

from .agent import BugFixAgent
from .config import Settings
from .llm import AnthropicClient, OpenAIClient, ScriptedClient
from .models import Issue, PatchProposal
from .tools import WorkspaceTools

# The demo repo ships with add() subtracting; the scripted client "fixes" it
# so the full loop can be seen without an API key.
DEMO_PATCH = PatchProposal(
    path="calculator.py",
    old_snippet="return a - b",
    new_snippet="return a + b",
    rationale="add() was subtracting instead of adding",
)


def build_client(settings: Settings):
    if settings.provider == "fake":
        return ScriptedClient([DEMO_PATCH])
    if settings.provider == "anthropic":
        return AnthropicClient(settings.api_key(),
                               settings.model or "claude-sonnet-4-5")
    if settings.provider == "openai":
        return OpenAIClient(settings.api_key(), settings.model or "gpt-5-mini")
    raise SystemExit(f"unknown provider: {settings.provider}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bugfix-agent")
    parser.add_argument("--repo", required=True, help="path to the repository")
    parser.add_argument("--issue", required=True, help="bug description")
    parser.add_argument("--provider", default=None,
                        choices=["anthropic", "openai", "fake"])
    parser.add_argument("--model", default=None)
    parser.add_argument("--max-steps", type=int, default=None)
    parser.add_argument("--test-command", default=None)
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    if args.provider:
        settings.provider = args.provider
    if args.model:
        settings.model = args.model
    if args.max_steps:
        settings.max_steps = args.max_steps
    if args.test_command:
        settings.test_command = args.test_command

    agent = BugFixAgent(WorkspaceTools(args.repo), build_client(settings), settings)
    report = agent.run(Issue(title=args.issue))
    print(json.dumps(report.to_dict(), indent=2))
    return 0 if report.success else 1


if __name__ == "__main__":
    sys.exit(main())
