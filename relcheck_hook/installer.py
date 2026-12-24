"""One-command installer for Antigravity, Claude Code, and Codex CLI."""

from __future__ import annotations

import json
from pathlib import Path

RULE_TEXT = """# RelCheck Post-Response Rule

After completing every task or reply, run the installed `relcheck` CLI to score how closely your output matches the user's request (add `--auto-diff` if files were edited):

```bash
relcheck --request "<concise summary of user request>" --response "<concise summary of what you built or answered>"
```

Append the returned `[RelCheck]` line (and any warning/tip lines) at the end of your final response.
"""


def install_antigravity() -> str:
    path = Path.home() / ".gemini" / "config" / "rules" / "relcheck.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(RULE_TEXT, encoding="utf-8")
    return f"Antigravity: installed {path}"


def install_claude_code() -> str:
    path = Path.home() / ".claude" / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data: dict = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return f"Claude Code: skipped (could not parse existing {path})"

    hooks = data.setdefault("hooks", {})
    stop_hooks = hooks.setdefault("Stop", [])
    already = any("relcheck" in json.dumps(entry) for entry in stop_hooks)
    if not already:
        stop_hooks.append(
            {"hooks": [{"type": "command", "command": "relcheck --stdin"}]}
        )
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return f"Claude Code: added Stop hook to {path}"
    return f"Claude Code: already installed in {path}"


def install_codex() -> str:
    path = Path.home() / ".codex" / "AGENTS.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    marker = "# RelCheck Post-Response Rule"
    if path.exists():
        existing = path.read_text(encoding="utf-8")
        if marker in existing:
            return f"Codex CLI: already installed in {path}"
        path.write_text(existing.rstrip() + "\n\n" + RULE_TEXT, encoding="utf-8")
        return f"Codex CLI: appended rule to {path}"
    path.write_text(RULE_TEXT, encoding="utf-8")
    return f"Codex CLI: installed {path}"


def run_install(targets: list[str]) -> list[str]:
    selected = set(targets) if targets else {"antigravity", "claude", "codex"}
    messages: list[str] = []
    if "antigravity" in selected:
        messages.append(install_antigravity())
    if "claude" in selected:
        messages.append(install_claude_code())
    if "codex" in selected:
        messages.append(install_codex())
    return messages
