"""CLI and stdin JSON hook entrypoint for relcheck-hook."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from relcheck_hook.installer import run_install
from relcheck_hook.scorer import score_response


def _read_stdin_payload() -> tuple[str, str]:
    raw = sys.stdin.read().strip()
    if not raw:
        return "", ""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return "", raw

    request = (
        data.get("request")
        or data.get("prompt")
        or data.get("user_message")
        or data.get("input")
        or ""
    )
    response = (
        data.get("response")
        or data.get("output")
        or data.get("assistant_message")
        or data.get("last_assistant_message")
        or ""
    )
    return str(request), str(response)


def _get_git_diff_stat() -> str:
    try:
        res = subprocess.run(
            ["git", "diff", "--stat"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        return res.stdout if res.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def main() -> int:
    # Support `relcheck install [antigravity|claude|codex]`
    if len(sys.argv) >= 2 and sys.argv[1] == "install":
        targets = sys.argv[2:]
        for msg in run_install(targets):
            print(msg)
        return 0

    parser = argparse.ArgumentParser(
        prog="relcheck",
        description="Score how closely a coding-agent response matches the user's request.",
    )
    parser.add_argument("--request", "-q", default=None, help="User prompt/request text.")
    parser.add_argument("--response", "-r", default=None, help="Agent response text.")
    parser.add_argument("--response-file", default=None, help="Path to a file containing the agent response.")
    parser.add_argument("--diff", default="", help="Optional `git diff --stat` output string.")
    parser.add_argument("--auto-diff", action="store_true", help="Automatically read `git diff --stat` from cwd.")
    parser.add_argument("--warn-below", type=int, default=50, help="Show warning gate below this score (default 50).")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    parser.add_argument("--stdin", action="store_true", help="Read JSON hook payload from stdin.")
    parser.add_argument("--min-score", type=int, default=0, help="Exit 1 if overall score is below this value.")
    args = parser.parse_args()

    request = args.request or ""
    response = args.response or ""

    if args.response_file:
        response = Path(args.response_file).read_text(encoding="utf-8")

    if args.stdin or (not request and not response and not sys.stdin.isatty()):
        s_req, s_resp = _read_stdin_payload()
        request = request or s_req
        response = response or s_resp

    if not request.strip() or not response.strip():
        print("[RelCheck] Provide both --request and --response (or JSON via --stdin).", file=sys.stderr)
        return 2

    diff_stat = args.diff or (_get_git_diff_stat() if args.auto_diff else "")
    report = score_response(request, response, diff_stat=diff_stat, warn_below=args.warn_below)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(report.format_line())

    return 0 if report.overall >= args.min_score else 1


if __name__ == "__main__":
    raise SystemExit(main())
