# RelCheck Setup (OpenAI Codex CLI)

Add this instruction to your `AGENTS.md`:

After finishing a task, run `relcheck --request "<user prompt>" --response "<final output summary>"` and include the resulting `[RelCheck]` score line in your summary.

For automated shell wrappers or CI pipelines, pipe JSON directly:
```bash
echo '{"request":"...","response":"..."}' | relcheck --stdin --min-score 60
```
