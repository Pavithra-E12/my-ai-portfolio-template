# Test log

Command: `python -m unittest discover -s tests -v`

Environment: local Python test run; no Groq API calls are made by these deterministic tests.

| # | Test input / scenario | Expected result | Result |
|---:|---|---|---|
| 1 | Amount exactly 5× other-transaction average | Amount rule does not trigger | PASS |
| 2 | Amount greater than 5× other-transaction average | Amount rule triggers | PASS |
| 3 | Customer has only one transaction | No amount outlier from self-comparison | PASS |
| 4 | Transaction city differs from home city | City rule triggers | PASS |
| 5 | City and home city differ only by letter case | City rule does not trigger | PASS |
| 6 | Transaction at 22:00 | Night rule triggers | PASS |
| 7 | Transaction at 05:59 | Night rule triggers | PASS |
| 8 | Transaction at 06:00 | Night rule does not trigger | PASS |
| 9 | Three rules trigger on one row | Risk is High | PASS |
| 10 | No rules trigger on a row | Row is not flagged; risk None | PASS |
| 11 | Missing required CSV column | Clear validation error | PASS |
| 12 | Empty input / invalid amount / duplicate transaction ID | Clear validation error | PASS |

**Summary: 12 passed, 0 failed.**

Prompt improvement: one change was made to the reviewer-note prompt to strengthen neutral wording and prevent unsupported claims. The rule-engine tests were re-run and all 12 passed. This confirms the prompt text change did not alter Pandas flags; it does not establish that live AI note quality improved. See `prompts/prompt_change_log.md`.
