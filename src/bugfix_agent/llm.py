"""Model clients behind one small interface.

The agent only needs one thing from a model: given the issue, the failing
test output, and source context, return one structured patch proposal.
Keeping that behind a protocol makes the loop testable with a scripted
client and portable across providers.
"""

from __future__ import annotations

import json
import urllib.request
from typing import Protocol

from .models import Issue, PatchProposal

SYSTEM_PROMPT = """You are a careful software engineer fixing one bug.
Reply with ONLY a JSON object, no markdown fences, in this shape:
{"path": "relative/file.py", "old_snippet": "exact existing code",
 "new_snippet": "replacement code", "rationale": "one sentence"}
The old_snippet must appear exactly once in the file. Make the smallest
change that fixes the bug. Do not edit tests unless the issue says to."""


class LLMClient(Protocol):
    def propose_patch(self, issue: Issue, failure_output: str,
                      context: str) -> PatchProposal:
        ...


def build_prompt(issue: Issue, failure_output: str, context: str) -> str:
    return (
        f"Bug report: {issue.title}\n{issue.body}\n\n"
        f"Failing test output:\n{failure_output}\n\n"
        f"Repository context:\n{context}\n\n"
        "Propose one patch as JSON."
    )


def parse_patch(text: str) -> PatchProposal:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned[cleaned.find("{"):]
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"model did not return JSON: {text[:200]!r}")
    return PatchProposal.from_dict(json.loads(cleaned[start:end + 1]))


class ScriptedClient:
    """Deterministic client for demos and tests; replays queued patches."""

    def __init__(self, patches: list[PatchProposal]) -> None:
        self._patches = list(patches)

    def propose_patch(self, issue: Issue, failure_output: str,
                      context: str) -> PatchProposal:
        if not self._patches:
            raise RuntimeError("scripted client ran out of patches")
        return self._patches.pop(0)


class AnthropicClient:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-5") -> None:
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is not set")
        self.api_key = api_key
        self.model = model

    def propose_patch(self, issue: Issue, failure_output: str,
                      context: str) -> PatchProposal:
        payload = json.dumps({
            "model": self.model,
            "max_tokens": 1024,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user",
                          "content": build_prompt(issue, failure_output, context)}],
        }).encode()
        request = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=payload,
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.load(response)
        text = "".join(block.get("text", "") for block in data["content"])
        return parse_patch(text)


class OpenAIClient:
    def __init__(self, api_key: str, model: str = "gpt-5-mini") -> None:
        if not api_key:
            raise ValueError("OPENAI_API_KEY is not set")
        self.api_key = api_key
        self.model = model

    def propose_patch(self, issue: Issue, failure_output: str,
                      context: str) -> PatchProposal:
        payload = json.dumps({
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",
                 "content": build_prompt(issue, failure_output, context)},
            ],
        }).encode()
        request = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "content-type": "application/json",
            },
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.load(response)
        return parse_patch(data["choices"][0]["message"]["content"])
