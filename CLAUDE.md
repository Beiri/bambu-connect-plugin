# CLAUDE.md

An OrcaSlicer Python plugin, published on OrcaCloud, that sends the current plate to Bambu Connect.
The whole plugin is [bambu_connect.py](bambu_connect.py). User docs are in [README.md](README.md), the
contributor rules and release process in [CONTRIBUTING.md](CONTRIBUTING.md), and the official sources and
the API contracts the code relies on in [docs/references.md](docs/references.md).

## Commands

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt   # once
.venv/bin/python -m pytest                                                # unit tests, fake `orca` module
.venv/bin/ruff check . && .venv/bin/ruff format --check .                 # lint and format
.venv/bin/python scripts/release_check.py [--tag vX.Y.Z | --notes]        # manifest, changelog, description
```

On Windows the venv's programs are in `.venv/Scripts` (`.venv\Scripts` in PowerShell), not
`.venv/bin`. Create it with `py -3.12 -m venv .venv`, then run the same commands with that path:

```powershell
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
.venv\Scripts\ruff check . ; .venv\Scripts\ruff format --check .
.venv\Scripts\python scripts/release_check.py [--tag vX.Y.Z | --notes]
```

This applies to every `.venv/bin/...` command in this repo's docs and skills, including `/release`.

The local Python may be older than OrcaSlicer's embedded 3.12, and CI runs 3.12. Keep code
3.9-compatible: `from __future__ import annotations`, and no `match` or other 3.10+ syntax.

## How the plugin works

- The **PEP 723 header** at the top of `bambu_connect.py` is the manifest OrcaSlicer reads: `name`,
  `description`, `author`, `version`. `pyproject.toml` is dev tooling only.
- **Pure helpers** at module level (`build_import_url`, `safe_stem`, `opener_command`, `launch_url`,
  `slice_problem`, `prune_exports`, `normalize_config`) take no host calls. Unit-test them directly.
- **`SendToBambuConnect.execute()`** runs on OrcaSlicer's Script worker thread:
  1. checks for `orca.host.tools`;
  2. reads `app_state`;
  3. checks the printer, asking with `orca.host.ui.message` if it isn't a Bambu Lab model;
  4. calls `plate_slice` and `project_export` (`sliced_3mf`) into `storage()/exports`;
  5. opens the `bambu-connect://import-file` URL.
- **`_call_tool()`** wraps `orca.host.tools.call`, follows `running` job replies with `app_wait`, and
  maps `ToolError` to `_SendError`.
- **Results:** `_SendError` becomes `ExecutionResult.failure(RecoverableError, msg)`, and
  `_CancelledError` (set by `on_cancelled()`) becomes `skipped`. Only real bugs raise.
- **Tests** run against [tests/fake_orca.py](tests/fake_orca.py), which mirrors only the `orca` API the
  plugin uses. [tests/conftest.py](tests/conftest.py) supplies a scripted host (`host` fixture) and
  records `subprocess.run` calls (`launches` fixture).

## Rules

- **Never rename** the capability `"Send to Bambu Connect"` or the file `bambu_connect.py`: they are
  identities for users' config, grants and the local plugin key. Tests guard the name. The manifest
  `name` ("Handoff for Bambu Connect") is only a display label and may change; don't make it Bambu Lab's bare product name.
- **Standard library only.** No dependencies in the header.
- **Minimal permissions.** They are declared only in `register_capabilities()`: today `tools=True`
  and one opener executable. Every new permission re-prompts every user, so justify it in the PR and
  the changelog.
- **No host calls at import time** or in `register_capabilities()`, other than the registration calls.
- **Threads:** `orca.host.ui.*` and `orca.host.tools.*` belong in Script `execute()`. Never call them
  from the UI thread or a slicing hook. `on_cancelled()` only sets a flag.
- **Files:** write only under `orca.host.plugin.storage()`. Don't open `os.devnull` or other paths
  outside it; the audit hook would prompt or deny.
- **Messages to users** say what happened and what to do next.
- **Never guess an `orca` API, a tool's arguments or its reply shape.** Use the `orca-api-reference`
  skill to check upstream source. Then mirror the API in `tests/fake_orca.py` and record the contract,
  with its source, in `docs/references.md`.
- **User-visible changes** get an entry under `## [Unreleased]` in `CHANGELOG.md`.
- **Releases** use the `/release` skill, and only when the user asks. Never tag, create a release or
  touch OrcaCloud on your own.

## Git

- `main` is the published branch. Work on a branch and merge through a PR.
- Commits end with the attribution line Claude Code provides.
- Don't push, tag or create releases unless the user asks.
