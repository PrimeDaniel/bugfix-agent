# Architecture

## Design goals

1. **Measured, not vibes** — every run produces a trace and the eval harness
   produces a pass rate.
2. **Small, reviewable edits** — patches are exact, unique snippet
   replacements, never whole-file rewrites.
3. **Bounded by default** — step budget, test timeout, repo-confined file
   access, no commits or pushes by the agent.
4. **Provider-portable** — the model sits behind one protocol method.

## Components

| Module | Responsibility |
| --- | --- |
| `models.py` | Issue, patch proposal, test result, step trace, report |
| `config.py` | Environment-based settings and API-key lookup |
| `tools.py` | Repo-confined file access, patch application, test runner |
| `llm.py` | Model clients (Anthropic, OpenAI, scripted) and patch parsing |
| `agent.py` | The reproduce → locate → patch → verify loop |
| `cli.py` | Argument parsing and JSON report output |

## Loop invariants

- Tests run before any patch: if they already pass, the agent stops.
- A patch is applied only when its snippet matches exactly once.
- The loop ends on passing tests, a failed patch, or the step budget —
  whichever comes first.
- The report always includes every step, so failures are debuggable.

## Known limitations

- Context gathering is naive (first N source files). Retrieval over larger
  repos is future work.
- Tests run as a local subprocess, which is fine for trusted repos only.
  A Docker sandbox is on the roadmap before pointing this at untrusted code.
- One patch per step; multi-file fixes need several steps.
