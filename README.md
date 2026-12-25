# BugFix Agent

An AI agent that takes a bug report and a repository, reproduces the failure,
proposes a patch, and verifies the fix by re-running the test suite — looping
until the tests pass or a step budget runs out.

Built as a portfolio project to explore practical agent engineering: tool use,
state machines, guardrails, traces, and measured evaluation instead of vibes.

## How it works

```mermaid
flowchart LR
    A[Issue + repo] --> B[Run tests]
    B -->|failing| C[Gather context]
    C --> D[LLM proposes patch]
    D --> E[Apply patch]
    E --> B
    B -->|passing| F[Report + trace]
```

1. **Reproduce** — run the repo's test command and capture the failure.
2. **Locate** — collect relevant source files and the failing output.
3. **Patch** — ask the model for one precise, structured edit
   (`path`, `old_snippet`, `new_snippet`, `rationale`).
4. **Verify** — apply the edit and re-run the tests. Repeat up to
   `--max-steps` times.
5. **Report** — emit a JSON report with every step, patch, and test result.

## Quickstart

```bash
git clone https://github.com/PrimeDaniel/bugfix-agent.git
cd bugfix-agent
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

Run the built-in demo (no API key needed — a scripted client plays the model):

```bash
cp -r examples/demo_repo /tmp/demo_repo
bugfix-agent --repo /tmp/demo_repo \
  --issue "add(2, 3) returns -1 instead of 5" \
  --provider fake
```

Run against a real model:

```bash
export ANTHROPIC_API_KEY=...        # or OPENAI_API_KEY with --provider openai
bugfix-agent --repo /path/to/repo \
  --issue "describe the bug here" \
  --test-command "python -m pytest -q" \
  --provider anthropic --max-steps 5
```

## Safety

- File access is confined to the target repo (path-traversal guarded).
- Patches must match an exact, unique snippet — no fuzzy edits.
- Every run is bounded by a step budget and a test timeout.
- The agent never commits or pushes; it only edits the working tree and
  reports. A human reviews the diff.

> Note: tests currently run as a local subprocess. Running untrusted repos
> should move to a Docker sandbox — see the roadmap.

## Evaluation

`evals/` contains 10 seeded-bug cases (wrong operator, off-by-one, inverted
and boundary comparisons, mutable default argument, wrong dict key, missing
`await`, integer division, case-sensitive string ordering, swallowed
exception) and a runner that reports a pass rate, so changes to prompts or
the loop can be measured instead of guessed. The cases run their tests with
pytest, which comes with the dev dependencies:

```bash
pip install -e ".[dev]"
python evals/run_evals.py
```

With the default scripted client the suite passes 10/10 — that verifies the
harness itself (loop, tools, reporting), not a model. To measure a real
provider on the same cases:

```bash
export ANTHROPIC_API_KEY=...   # or OPENAI_API_KEY with --provider openai
python evals/run_evals.py --provider anthropic
```

## Roadmap

- [ ] Docker sandbox for test execution
- [ ] GitHub integration: read an issue, open a PR with the verified patch
- [ ] MCP tool server (filesystem / git / GitHub tools)
- [ ] LangGraph orchestration with human-approval checkpoints
- [ ] Larger eval set with real-world bugs and cost tracking

## License

MIT
