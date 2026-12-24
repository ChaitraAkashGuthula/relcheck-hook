# RelCheck Post-Response Rule (Antigravity)

Add this rule to your workspace `.agent/rules/relcheck.md` or global rules:

After completing a non-trivial task, run:
```bash
relcheck --request "<summary of user request>" --response "<summary of what you built/answered>"
```
Append the single-line `[RelCheck]` score badge at the end of your final response so the user can immediately see relevance, concept coverage, drift, and any missed terms.
