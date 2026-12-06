---
name: quality-gate
description: Run offline regression tests and diagnose failures
---
# Run offline regression tests and diagnose failures
Read AGENTS.md first.
1. Install declared development tools in an isolated authorized development environment only.
2. Run ruff correctness checks and unittest with coverage.
3. Inspect failing logs and fix root causes without deleting tests.
4. Report pass/fail and coverage from actual output. Never run mining.
