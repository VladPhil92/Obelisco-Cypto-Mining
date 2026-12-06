# Advanced Quality Engineering v0.9.6

Existing unittest and Rust workflows remain. Independent CI jobs install explicitly versioned direct development tools, not runtime dependencies. Transitive versions are resolved by pip, not fully locked; freeze is printed in audit. Hypothesis 6.138.2, pytest 9.0.3, mypy 1.18.2, Playwright 1.65.3, pip-audit 2.9.0. Selected versions, not a claim of latest or vulnerability-free status. Browser tests use Chromium on Python 3.12 Windows/Linux; property/type checks use Python 3.10/3.12 on both. Audit uses Python 3.12 Linux, queries vulnerability databases and fails on reported vulnerabilities or collection errors. Not a comprehensive audit; does not cover Rust, Chromium CVEs, OS or unshipped XMRig. Audit other Python environments before release. CodeQL, dependency review, full transitive lock, SBOM and coverage thresholds remain future gates.

## Commands in isolated development environment
    python -m pip install -r requirements-quality.txt
    python -m mypy --strict --follow-imports=silent obelisco/validation.py
    python -m pytest quality/test_properties.py -q
    python -m pip install -r requirements-browser.txt
    python -m playwright install chromium
    python -m pytest quality/test_browser.py -q
    python -m pip install -r requirements-audit.txt
    python -m pip_audit --local --strict

Linux runners use playwright install --with-deps chromium. Never ship Chromium or these tools with the application. No mining, wallet keys, remote process execution or real cryptocurrency transactions in CI. Browser fixtures create disposable SQLite history and block external HTTP requests. Tests exercise all ten modules, historical reports, export, malformed input and narrow-screen keyboard navigation; not a complete accessibility audit. Hypothesis tests use bounded deterministic generation for JSON, exact amounts and terminal state invariants. Strict typing is initially limited to validation.py; JSON remains dynamic. Preserve actual logs, do not claim success before CI. Rust formatting corrected; prototype remains inert and independent.

## References
https://hypothesis.readthedocs.io/
https://docs.pytest.org/
https://mypy.readthedocs.io/
https://playwright.dev/python/
https://github.com/pypa/pip-audit
