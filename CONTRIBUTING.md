# Contributing

Thanks for helping. Issues and pull requests are welcome. Report security problems privately
instead, as [SECURITY.md](SECURITY.md) describes.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
```

On Windows, install Python 3.12 if you don't have it (`winget install Python.Python.3.12`), then
run this in PowerShell. A Windows venv keeps its programs in `.venv\Scripts`, not `.venv/bin`:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
```

Before you open a pull request, run:

```bash
.venv/bin/python -m pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

On Windows:

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\ruff check .
.venv\Scripts\ruff format --check .
```

CI runs the same checks on Windows, macOS and Linux.

## Rules that protect users

OrcaSlicer identifies a plugin and its settings by names. Changing those names silently breaks every
user's installation, so these rules apply:

- **Never rename the capability** `"Send to Bambu Connect"` (`CAPABILITY_NAME`). Presets, the stored
  config and permission grants all refer to it. A test guards this.
- **Never rename the file** `bambu_connect.py`. Its stem is the plugin key, which names the plugin's
  storage folder.
- **The manifest `name` may change.** It is only the label in File › Plugins. Keep it distinct from
  Bambu Lab's product names, so the plugin isn't mistaken for their app.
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

Releases are published from GitHub to [OrcaCloud](https://cloud.orcaslicer.com) by
[`.github/workflows/release.yml`](.github/workflows/release.yml), which follows OrcaCloud's guide
[Publish from GitHub](https://cloud.orcaslicer.com/wiki/#publish-from-github). Claude Code users can run
`/release X.Y.Z` to do the steps below.

### One-time OrcaCloud setup

OrcaCloud publishes only to a plugin listing that already exists, so create it once by hand:

1. Sign in at [cloud.orcaslicer.com](https://cloud.orcaslicer.com) and open **Plugins › Shared**.
2. Click **+** to create the plugin. Fill in the form:
   - **Type:** Script.
   - **Plugin files:** a copy of `bambu_connect.py` named `bambu_connect_any.py`. OrcaCloud requires a
     target OS suffix such as `_any`.
   - **Icon:** [`docs/icon.png`](docs/icon.png) (320×320, the size OrcaCloud stores). Its source is
     [`docs/icon.svg`](docs/icon.svg); after editing it, run `swift scripts/render_icon.swift` on
     macOS to update the PNG.
   - **Description:** the contents of [`docs/orca-cloud.md`](docs/orca-cloud.md).
   - **Version:** `0.0.1`. This is a placeholder: every release from GitHub must have a higher version.
   - **Min. OrcaSlicer version:** `2.6.0`.
   - **Tags:** `bambu, bambu connect, bambu lab, printing, script`.
   - **Public plugin:** off for now.
3. Open the plugin, click **Edit plugin**, and under **GitHub publishing** connect
   `Beiri/bambu-connect-plugin`. Copy the **Release workflow URL for this plugin**.
4. Store that URL as a repository **variable**, not a secret: it isn't sensitive, and the workflow
   authenticates with GitHub's OIDC token.

   ```bash
   gh variable set ORCACLOUD_PUBLISH_URL --body "https://api.orcaslicer.com/api/v1/plugin-publish/plugins/<id>/releases"
   ```

5. After the first release has published, check the listing, then turn **Public plugin** on.

Until `ORCACLOUD_PUBLISH_URL` is set, releases still go to GitHub. The OrcaCloud job only leaves a
notice.

### Each release

1. Bump `version` in the header of `bambu_connect.py`. Use semantic versioning.
2. Move the `Unreleased` notes in `CHANGELOG.md` into a new `## [X.Y.Z] - YYYY-MM-DD` entry, and update
   the compare links at the bottom.
3. Run the checks:

   ```bash
   .venv/bin/python -m pytest && .venv/bin/ruff check . && .venv/bin/python scripts/release_check.py --tag vX.Y.Z
   ```

4. Commit `Release vX.Y.Z` on a branch and open a pull request. `main` accepts changes only through
   a pull request whose checks pass. When they pass, squash-merge it.
5. After the merge, create the GitHub Release. Its notes are the changelog entry:

   ```bash
   gh release create vX.Y.Z --target main --title "Handoff for Bambu Connect vX.Y.Z" \
     --notes-file <(.venv/bin/python scripts/release_check.py --notes)
   ```

   Create it yourself, with `gh` or in the web UI. A release that another workflow creates with
   `GITHUB_TOKEN` doesn't start the Release workflow. Run the command in bash: Windows PowerShell
   writes files with a byte-order mark, which breaks the first heading of the notes. On Windows, use
   Git Bash and write `.venv/Scripts/python` where these steps say `.venv/bin/python`.
6. The **Release** workflow then:
   - runs the tests;
   - checks the tag against the plugin version;
   - attaches `bambu_connect.py` to the release;
   - publishes `bambu_connect_any.py` to OrcaCloud, with the changelog entry as release notes and
     `docs/orca-cloud.md` as the listing description.

   Its log shows only the publish status, the version and the risk level from OrcaCloud's automated
   review.

If the OrcaCloud step fails, its log gives the reason:

| Error | Meaning |
| --- | --- |
| `401` | The repository isn't the one connected to the plugin. |
| Version error | The tag isn't higher than the plugin's current OrcaCloud version. |
| `503` | An automated check didn't finish. Re-run the job, which is safe. |

Updating a plugin makes OrcaSlicer ask its users for the plugin's permissions again. Mention any new
permission in the changelog.
