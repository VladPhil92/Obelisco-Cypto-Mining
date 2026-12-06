# Obelisco Desktop v0.8

Local Tkinter workbench for ten offline modules: hardware, algorithm catalog, experiment plan, paired research, twin, Bayesian, predictive, economic comparison, rewards reconciliation and unified intelligence. Select a module and input file or the bundled repository example. Reports show provenance, summary and full JSON, with export. A single worker thread executes bounded analysis while the UI remains responsive; no mining controls, remote services or wallet fields. No automatic sensor capture or model application. History in workspace/results/history.sqlite3 stores local reports and SHA-256 payload digests; the digest detects accidental changes, not hostile tampering. Do not commit results or share sensitive imported data. SQLite is standard-library; Tkinter requires a graphical Python installation.

Launch later from a repository checkout (not necessary for development now):
    python -m obelisco desktop --workspace .
On Windows, use Python with Tcl/Tk enabled. On Linux install the distribution's Python Tk package if missing (e.g. python3-tk on Debian/Ubuntu). The CLI remains usable without Tk. Example inputs are in experiments/ within the checkout; an installed wheel does not include the fixtures.

The UI exposes default analysis parameters; advanced parameters remain available through the CLI. History lists the latest 100 reports; export any opened report. Desktop tests exercise the headless workbench and SQLite, not actual graphical interaction. Manual Windows/Linux UI smoke test and real hardware validation pending.

# Development tooling

From an isolated virtual environment:
    python -m pip install -r requirements-dev.txt
    python -m pip install --no-build-isolation --no-deps .
    python -m ruff check obelisco tests
    python -m coverage run -m unittest discover -s tests -v
    python -m coverage report -m

Pinned build/dev tools are installed by CI on Windows/Linux (Python 3.10/3.12), not on the user's PC. Ruff initially checks syntax and undefined names, not full style compliance. Coverage is reported without an arbitrary threshold until baseline is established. No external runtime PyPI dependencies. No GPU/ASIC adapter installation. XMRig is not downloaded or run.

# Agents and skills

AGENTS.md is the shared policy. GitHub agent profiles in .github/agents and skills in .github/skills are discoverable by compatible Copilot clients. They are not active workers or installed global applications; activation requires an eligible client/account and explicit invocation. No MCP secrets, API keys or paid services configured. Reference: https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills

Python 3.10 requiere tomli para que Coverage lea pyproject.toml; la dependencia está fijada condicionalmente en requirements-dev.txt. Python 3.11+ usa tomllib de la biblioteca estándar.

The rewards module accepts schema 1 and 2 manual exports. See REWARDS_CENTER.md.

RC6: see DESKTOP_EXPERIENCE.md for the current twelve-module analysis package, launcher, bundled examples and preferences. Historical v0.8 instructions above refer to the development checkout; packaged command syntax differs.
