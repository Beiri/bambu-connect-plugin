# Contributing

Thanks for helping. Issues and pull requests are welcome.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
```

Before you open a pull request, run:

```bash
.venv/bin/python -m pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

CI runs the same checks on Windows, macOS and Linux.

## Rules that protect users

OrcaSlicer identifies a plugin and its settings by names. Changing those names silently breaks every
user's installation, so these rules apply:

- **Never rename the capability** `"Send to Bambu Connect"` (`CAPABILITY_NAME`). Presets, the stored
  config and permission grants all refer to it. A test guards this.
- **Never rename the file** `bambu_connect.py`. Its stem is the plugin key, which names the plugin's
  storage folder.
- **Keep the plugin to Python's standard library.** Plugins share one interpreter, and dependencies
  slow down installation.
- **Ask for as little permission as possible.** Every new permission becomes a new prompt for every
  user on every update. Write files only under `orca.host.plugin.storage()`.
- **Keep the code single-file and stdlib-importable.** OrcaSlicer loads exactly one entry file, and
  the tests import it with a fake `orca` module.
- **Follow OrcaSlicer's plugin threading rules.** A Script `execute()` runs on a worker thread:
  `orca.host.ui.*` and `orca.host.tools.*` calls are fine there. Never call them from a slicing hook.
- **Report anticipated failures** with `ExecutionResult.failure(PluginResult.RecoverableError, ...)`
  and a message that tells the user what to do. Let only real bugs raise.

## Releasing

1. Bump `version` in the header of `bambu_connect.py`. Use semantic versioning.
2. Move the `Unreleased` notes in `CHANGELOG.md` into a new `## [X.Y.Z] - YYYY-MM-DD` entry.
3. Run `python scripts/release_check.py --tag vX.Y.Z`.
4. Commit, then tag and push:

   ```bash
   git tag vX.Y.Z && git push origin main vX.Y.Z
   ```

5. The **Release** workflow checks the tag against the header version and runs the tests. It then
   creates a GitHub Release with `bambu_connect.py` attached and the changelog entry as notes.
6. Upload the same `bambu_connect.py` to OrcaCloud as a new version of the plugin. Paste the changelog
   entry into its release notes, since OrcaSlicer's Changelog tab shows them.

Updating a plugin makes OrcaSlicer ask its users for the plugin's permissions again. Mention any new
permission in the changelog.
