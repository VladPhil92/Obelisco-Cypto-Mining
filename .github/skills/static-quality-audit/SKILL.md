---
name: static-quality-audit
description: Review type boundaries and Python dependency audit
---
Read AGENTS.md and docs/QUALITY_ENGINEERING.md.
Run strict mypy on typed validation code and pip-audit in isolated CI. Report scope, resolved versions and advisory findings. Do not silently ignore vulnerabilities or relax checks.
