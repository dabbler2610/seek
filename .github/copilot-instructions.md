# Copilot Instructions for this Repo

These notes capture how this project is structured and how to be productive quickly as an AI coding agent. Keep guidance specific to this codebase.

## Overview
- Purpose: Terminal-first agentic UI built with Textual and Typer.
- Entry: `typer` app in `src/seekcli/main.py` launches a `textual` App UI.
- Package: `seekcli` (Python 3.10+), managed with Poetry, in-project venv `.venv`.

## Architecture
- CLI bootstrap: `appcli` (Typer) with a callback-only flow; no subcommands yet.
  - `--version|-v` handled via `_app_version_callback` (gradient ASCII print + exit).
  - Global help option annotation `_HELP_OPTION` from `seekcli.__init__`.
- UI: `AppUI` (`src/seekcli/appUI.py`) is a Textual `App` composed of:
  - `AppInfo`: banner + description (gradient text via `rich-gradient`).
  - `AppMainHelp`: static help area (strings contain `/help`, `/new`, `/agents` hints; not wired yet).
  - `AppUIPrompt`: prompt symbol + `TextArea` for user intent.
- Styling: `CSS_PATH = "appcss/main.tcss"` with class/id selectors for the above Containers.
- Shared constants/utilities live in `src/seekcli/__init__.py`:
  - App metadata, colors, and Rich/Typer style overrides.
  - `gradient_ascii()` for color-interpolated ASCII output.

## Developer Workflows
- Install (creates in-project venv):
  ```bash
  poetry install
  ```
- Run TUI (Typer callback launches Textual app):
  ```bash
  poetry run seekcli
  ```
- Version/help from CLI:
  ```bash
  poetry run seekcli --version
  poetry run seekcli --help
  ```
- Alternate direct module run (equivalent behavior):
  ```bash
  poetry run python -m seekcli.main --version
  ```

## Project Conventions
- Centralize CLI styles and app text in `seekcli/__init__.py`; import from there instead of redefining.
- UI composition pattern: small `Container` subclasses with `compose()` + `Static`/`TextArea`; wire them in `AppUI.compose()`.
- CSS selectors use Container class names and ids (e.g., `AppInfo #appbanner`, `AppUIPrompt #user_intent`). Keep ids stable when adding widgets.
- Keep `CSS_PATH` relative to the package; place theme files under `src/seekcli/appcss/`.
- Typer callback-only flow: keep the current callback entry and avoid introducing subcommands or keyboard handling for now. The app always calls `AppUI.run()` unless an eager option exits.

## Integration Details
- Dependencies: `textual`, `typer`, `rich`, `rich-gradient` (see `pyproject.toml`).
- Script entry point (Poetry): `[tool.poetry.scripts] seekcli = "seekcli.main:appcli"`.
- Version source of truth: `seekcli.__version__` used in UI subtitle and `--version` output.

## Examples
- Print gradient ASCII (used by `--version`): see `seekcli.gradient_ascii()`; start/end colors like `(200,126,187)` → `(236,217,233)`.
- Add a UI section: create a `Container` subclass and add it in `AppUI.compose()`; style in `appcss/main.tcss` with an id set on the `Static`.
- Extend CLI while staying callback-only: add eager options (e.g., `--version`, `--help`) via Annotated `typer.Option` in `main.py` and keep `invoke_without_command=True`.

## Notes
- The help hints (`/help`, `/new`, `/agents`, `ctrl+x` combos) are presentation-only right now; no command handling is implemented yet.
- No tests currently present; prioritize manual runs via Poetry when modifying UI/CLI behavior.

## File Organization Standards

**CRITICAL: Always follow these conventions for all generated files.**

### Test Files (`tests/`)
- **Location**: All test files MUST be placed in the `tests/` directory at project root
- **Naming**: Use descriptive names with `test_` prefix (e.g., `test_log_analyzer.py`, `test_docker_sandbox.py`)
- **Purpose**: Unit tests, integration tests, validation scripts
- **Execution**: Run with `poetry run python tests/test_<name>.py` or pytest
- **Examples**:
  - `tests/test_log_analyzer.py` - Log analyzer feature tests
  - `tests/test_openapi_generator.py` - OpenAPI test generation validation
  - `tests/test_rich_markup.py` - Rich markup escaping verification

### Utility Scripts (`tests/scripts/`)
- **Location**: All utility/helper scripts MUST be placed in `tests/scripts/`
- **Naming**: Descriptive action-based names (e.g., `fix_docker_path.sh`, `check_dependencies.py`)
- **Purpose**: Setup scripts, environment fixes, verification utilities, debugging helpers
- **Execution**: Make executable with `chmod +x` before running
- **Examples**:
  - `tests/scripts/fix_docker_path.sh` - Docker PATH configuration
  - `tests/scripts/verify_install.py` - Validate Poetry environment
  - `tests/scripts/check_markup.sh` - Scan for unescaped Rich markup

### Documentation (`..github/issue_res_docs/`)
- **Location**: All implementation/issue docs MUST be placed in `.github/issue_res_docs/`
- **Naming**: Use UPPER_SNAKE_CASE for major docs, descriptive names for issues
- **Purpose**: Issue resolutions, enhancement documentation, implementation notes, technical summaries
- **Format**: Markdown (.md) with proper structure
- **Examples**:
  - `.github/issue_res_docs/LOG_ANALYZER_ENHANCEMENTS.md` - Feature implementation details
  - `.github/issue_res_docs/DOCKER_VERSION_CONFLICT_FIX.md` - Bug fix documentation
  - `.github/issue_res_docs/RICH_MARKUP_ESCAPING.md` - Security/stability improvements

### When to Create Each File Type

**Create test file when**:
- Implementing new agent functionality
- Adding new tools or utilities
- Fixing bugs that need regression prevention
- User requests validation or testing

**Create script file when**:
- Setting up development environment
- Fixing system configuration issues
- Creating debugging/diagnostic utilities
- Automating repetitive tasks

**Create documentation file when**:
- Resolving reported issues
- Implementing new features or enhancements
- Making architectural changes
- Completing multi-step implementations
- User explicitly requests documentation

### Quick Reference

```
seek/
├── tests/                          ← All test files here
│   ├── test_log_analyzer.py
│   ├── test_openapi_generator.py
│   └── scripts/                    ← All utility scripts here
│       ├── fix_docker_path.sh
│       └── verify_install.py
├── .github/
│   └── issue_res_docs/             ← All documentation here
│       ├── LOG_ANALYZER_ENHANCEMENTS.md
│       └── DOCKER_VERSION_CONFLICT_FIX.md
└── src/seekcli/                    ← Source code only
```

**Remember**: These conventions ensure consistency and maintainability. Always place files in the correct directory when implementing features, fixing issues, or documenting work.
