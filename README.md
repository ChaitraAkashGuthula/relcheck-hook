# relcheck-hook

A lightweight, zero-dependency post-response relevance scorer for **Antigravity**, **Claude Code**, and **OpenAI Codex CLI**.

After every response, `relcheck-hook` measures how closely the agent's answer and edited files (`git diff --stat`) match your prompt, flags low-relevance drift with a warning, and suggests concrete prompt improvements—in under 15 ms with pure Python standard library.

## Features

- **Zero dependencies** — Pure Python stdlib (`>= 3.10`). No API keys, no background servers, no network calls.
- **Code-change awareness** — Pass `--auto-diff` (or `--diff`) to check whether modified filenames in `git diff --stat` align with your request.
- **Drift warning gate** — Flags answers scoring below `--warn-below` (default `50`) with an inline warning.
- **Prompt improvement tips** — Lists missed concepts, weakly matching edited files, and what constraints to add next time.
- **One-command setup** — `relcheck install` wires the hook into Antigravity, Claude Code, and Codex CLI safely without overwriting existing config.
- **CI-ready** — Supports `--json`, `--stdin` JSON hook payloads, and `--min-score` exit codes.

## Repository layout

```text
relcheck-hook/
├── relcheck_hook/
│   ├── __init__.py       # Public exports (ScoreReport, score_response)
│   ├── scorer.py         # Relevance, coverage, drift, diff, and tip engine
│   ├── cli.py            # CLI flags, stdin JSON parser, git diff reader
│   └── installer.py      # Idempotent installer for Antigravity, Claude Code, Codex
├── hooks/
│   ├── antigravity_rule.md
│   ├── claude_code_settings.json
│   └── codex_hook.md
├── tests/
│   └── test_scorer.py    # Unit tests (stdlib unittest)
├── pyproject.toml
├── LICENSE
└── README.md
```

## Installation

### 1. Clone and install editable

```bash
git clone https://github.com/ChaitraAkashGuthula/relcheck-hook.git
cd relcheck-hook
pip install -e .
```

### 2. Wire into your coding agents

Install for all supported agents in one command:

```bash
relcheck install
```

Or target specific agents:

```bash
relcheck install antigravity
relcheck install claude
relcheck install codex
```

Where each integration is written:
- **Antigravity:** `~/.gemini/config/rules/relcheck.md`
- **Claude Code:** `~/.claude/settings.json` (merges a `Stop` hook running `relcheck --stdin`)
- **Codex CLI:** `~/.codex/AGENTS.md` (appends the post-response rule)

## Usage

### Direct CLI check

```bash
relcheck \
  --request "Add Redis caching to API" \
  --response "Added Redis caching to API endpoints." \
  --diff "src/redis_cache.py | 42 ++++++++++++++++++++++"
```

Output:

```text
[RelCheck] 86/100 (relevance 92% · coverage 100% · drift: low · code match 45%)
```

### Off-topic edit detection

```bash
relcheck \
  --request "Fix auth login bug in api/auth.py" \
  --response "Updated CSS grid spacing in dashboard.css" \
  --diff "dashboard.css | 12 ++++++------"
```

Output:

```text
[RelCheck] 0/100 (relevance 0% · coverage 0% · drift: high · code match 0% · missed: fix, auth, login, bug)
  ⚠ Score 0/100 is below threshold (50). Tighten the answer to directly address the request.
  → Tip: Explicitly cover [fix, auth, login, bug] (or add those exact constraints to your prompt). Edited files (dashboard.css) weakly match the prompt—specify target filenames in the prompt. Ask for a focused, shorter answer tied to the exact goal to reduce drift.
```

### Automatic `git diff --stat`

```bash
relcheck --request "Refactor JWT middleware" --response "Updated JWT verification logic." --auto-diff
```

### Stdin JSON hook mode

```bash
echo '{"prompt":"Add caching to the API","last_assistant_message":"Added Redis caching to API endpoints."}' | relcheck --stdin
```

### Structured JSON and gating

```bash
relcheck --request "Add Redis caching" --response "Added Redis caching." --json --min-score 60
```

## Running tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
