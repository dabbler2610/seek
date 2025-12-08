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

## Follow this while generating tests, scripts to check issue resolution and summary documents on issue resolution
- Save tests you generate to project directory `tests`
- Save all scripts you generate to project directory `tests/scripts`
- Save all issue resolution documents you generate to project directory `.github/issue_res_docs`
