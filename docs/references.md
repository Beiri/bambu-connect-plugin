# References

The official documentation and upstream sources this plugin is built on, and the contracts it relies
on. Consult these before changing how the plugin talks to OrcaSlicer, OrcaCloud or Bambu Connect.

**Last checked: 2026-12-08**, against OrcaSlicer `main` at
[`69405de`](https://github.com/OrcaSlicer/OrcaSlicer/commit/69405de65f18d0afd9807c1e4dccd80971722378)
(version `2.6.0-dev`). The "no narrower permission" and "manifest `name`" rows were checked later the same day, at
[`8f7fe7b`](https://github.com/OrcaSlicer/OrcaSlicer/commit/8f7fe7b54be74effac0cad498dbeb4c604940c57).
When you re-check a fact, update this date and the contract it supports.

How to read upstream sources quickly is in
[`.claude/skills/orca-api-reference/SKILL.md`](../.claude/skills/orca-api-reference/SKILL.md).

## OrcaSlicer plugin documentation (wiki)

| Page | Use it for |
| --- | --- |
| [Plugin development](https://www.orcaslicer.com/wiki/developer_reference/plugin_development/plugin_development) | Overview: the PEP 723 manifest, capability types, lifecycle, host UI, config, logs |
| [Getting started with plugins](https://www.orcaslicer.com/wiki/plugins/plugins_getting_started.html) | What users see: installing, activating, the Plugins window |
| [Local plugins](https://www.orcaslicer.com/wiki/plugins/plugins_local.html) | Installing a `.py` or `.whl` from disk |
| [Managing plugins](https://www.orcaslicer.com/wiki/plugins/plugins_management.html) | The Plugins window's tabs: info, description, config, changelog, diagnostics |
| [Plugin system](https://www.orcaslicer.com/wiki/developer_reference/plugin_development/plugin_system.html) | Architecture: discovery, loading threads, reload, install layout |
| [Plugin audit hook](https://www.orcaslicer.com/wiki/developer_reference/plugin_development/plugin_audit_hook.html) | The permission system: audited events, implicit roots, denied paths, prompts |
| API reference: [registry](https://www.orcaslicer.com/wiki/developer_reference/plugin_development/api_reference/registry.html), [lifecycle events](https://www.orcaslicer.com/wiki/developer_reference/plugin_development/api_reference/lifecycle_events.html), [slicing](https://www.orcaslicer.com/wiki/developer_reference/plugin_development/api_reference/slicing.html), [host](https://www.orcaslicer.com/wiki/developer_reference/plugin_development/api_reference/host.html), [host UI](https://www.orcaslicer.com/wiki/developer_reference/plugin_development/api_reference/host_ui.html), [script](https://www.orcaslicer.com/wiki/developer_reference/plugin_development/api_reference/script.html), [printer agent](https://www.orcaslicer.com/wiki/developer_reference/plugin_development/api_reference/printer_agent.html) | Per-module API. The wiki lags the source; when they disagree, trust the source |

## OrcaSlicer source (authoritative)

Paths are in [github.com/OrcaSlicer/OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer) on `main`.

| Path | Use it for |
| --- | --- |
| [`.claude/skills/orca-plugins/`](https://github.com/OrcaSlicer/OrcaSlicer/tree/main/.claude/skills/orca-plugins) | Upstream's own plugin guide: rules, capability types, host API, permissions, concurrency, packaging, testing, patterns |
| [`docs/HLSD/mcp-tools.md`](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/docs/HLSD/mcp-tools.md) | Every command `orca.host.tools.call()` can run, with arguments and behaviour |
| [`docs/HLSD/plugin-permissions.md`](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/docs/HLSD/plugin-permissions.md) | The full permission policy, including how process targets are matched |
| [`docs/HLSD/python-plugin-async-bridge.md`](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/docs/HLSD/python-plugin-async-bridge.md) | The Script worker thread, async `execute()`, cancellation |
| [`src/slic3r/plugin/host/PluginHostTools.cpp`](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/src/slic3r/plugin/host/PluginHostTools.cpp) | `orca.host.tools`: `call()`, job replies, `ToolError` |
| [`src/slic3r/plugin/host/PluginHostApp.cpp`](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/src/slic3r/plugin/host/PluginHostApp.cpp) | `orca.host.plater()`, `app_info()`, `selected_printer()`; which calls need the UI thread |
| [`src/slic3r/plugin/host/PluginHostPresets.cpp`](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/src/slic3r/plugin/host/PluginHostPresets.cpp) | `preset_bundle()`, `Preset.config_value()` |
| [`src/slic3r/plugin/PythonPluginBridge.cpp`](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/src/slic3r/plugin/PythonPluginBridge.cpp) | The `orca` module: `ExecutionResult`, `PluginResult`, `LifecycleEvent`, registration |
| [`src/slic3r/GUI/Mcp/Tools/`](https://github.com/OrcaSlicer/OrcaSlicer/tree/main/src/slic3r/GUI/Mcp/Tools) `AppTools.cpp`, `PlateTools.cpp`, `ProjectTools.cpp` | The exact schemas and reply shapes of `app_state`, `app_wait`, `plate_slice` and `project_export` |
| [`src/slic3r/GUI/Operations/RunStatus.cpp`](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/src/slic3r/GUI/Operations/RunStatus.cpp) | What each slice outcome (`ok`, `error`, `cancelled`, `empty`, `skipped`) means |
| [`tools/mcp/tests/plugins/`](https://github.com/OrcaSlicer/OrcaSlicer/tree/main/tools/mcp/tests/plugins) | Working plugins that call `orca.host.tools`, including the job-wait pattern |
| [`sandboxes/*.py`](https://github.com/OrcaSlicer/OrcaSlicer/tree/main/sandboxes) | Example plugins of every capability type |
| [`src/slic3r/GUI/SpeedDialDialog.cpp`](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/src/slic3r/GUI/SpeedDialDialog.cpp), [`resources/web/dialog/SpeedDial/speeddial.js`](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/resources/web/dialog/SpeedDial/speeddial.js), [`src/slic3r/GUI/Shortcuts.cpp`](https://github.com/OrcaSlicer/OrcaSlicer/blob/main/src/slic3r/GUI/Shortcuts.cpp) | The Speed Dial steps in the README: Space and **Open Speed Dial** open it, Ctrl/⌘+B pins an action, Alt/⌥+digit runs a favorite, 10 favorites at most, the run-plugin question (checked at `8f7fe7b`) |
| [Releases](https://github.com/OrcaSlicer/OrcaSlicer/releases) | Which version ships an API (compare a path at a tag; see the skill) |

## OrcaCloud (publishing)

| Page | Use it for |
| --- | --- |
| [Shared plugins](https://cloud.orcaslicer.com/wiki/#plugins-shared-plugins) | Managing our listing: sharing, visibility, deleting |
| [Create a plugin](https://cloud.orcaslicer.com/wiki/#plugins-create-a-plugin) | The listing form: files, icon, description, version, minimum OrcaSlicer version, tags, public toggle |
| [Publish from GitHub](https://cloud.orcaslicer.com/wiki/#publish-from-github) | The OIDC publish workflow that `release.yml` adapts, the description file, failure codes |
| [Plugins FAQ](https://cloud.orcaslicer.com/wiki/#plugins-faq) | File types, the OS suffix, subscribing, private repositories |

## Bambu Lab

| Page | Use it for |
| --- | --- |
| [Bambu Connect](https://wiki.bambulab.com/en/software/bambu-connect) | What Bambu Connect is, downloads, and the `bambu-connect://import-file` example |
| [Third-party integration](https://wiki.bambulab.com/en/software/third-party-integration) | The URL scheme's parameters and encoding rules for third-party software |
| [Updates and Third-Party Integration with Bambu Connect](https://blog.bambulab.com/updates-and-third-party-integration-with-bambu-connect/) | Background: why third-party slicers go through Bambu Connect |

Some automated fetch tools get HTTP 402 from the Bambu Lab wiki. Plain `curl -sL` works and returns
the full page (see the `orca-api-reference` skill).

## Contracts this plugin depends on

Each one is what the code assumes, and where that was verified. If upstream changes one, change the
code, [`tests/fake_orca.py`](../tests/fake_orca.py) and this table together.

| Contract | Used in `bambu_connect.py` | Source |
| --- | --- | --- |
| Import link: `bambu-connect://import-file?path=<encodeURIComponent(path)>&name=<encodeURIComponent(name)>&version=1.0.0`, with `version` fixed at `1.0.0` | `build_import_url()` | Bambu wiki: Bambu Connect › *Launching Bambu Connect from Third-Party Software*, and Third-party integration (both read verbatim 2026-12-08) |
| On macOS, an import link that starts Bambu Connect from closed opens the app but imports nothing; it works when the app is already running. The window subscribes to the link IPC (`electronAPI.onReceivedOpenCbUrl`) only once its interface script runs, and has no way to ask for a link received before that. The plugin can only tell the user to send again | `success_message()` | Reproduced by the maintainer with Bambu Connect 2.6.0-beta.0 on macOS (2026-12-08); that version's `app.asar` preload and renderer bundles |
| Bambu Connect imports only **sliced** files (`.gcode.3mf`), not project `.3mf` files | exports `sliced_3mf` | Bambu forum "Bambu Connect - file format error"; Bambu wiki |
| `orca.host.tools` exists from OrcaSlicer 2.6 (absent at tag `v2.5.3`) | the guard in `_send()`, `MIN_ORCASLICER_VERSION` | `PluginHostTools.cpp` present on `main`, absent at `v2.5.3` |
| `tools.call()` returns a dict. A call outliving its reply budget returns `{status: "running" \| "blocked_by_dialog", job}`, then `app_wait {for: "job", job, timeout_s ≤ 50}`. Errors raise `orca.host.tools.ToolError` with `.details["code"]`; `tools_not_allowed` means the permission is missing | `_call_tool()` | `PluginHostTools.cpp`; `AppTools.cpp` (`app_wait`); fixture `mcp_tools_fixture.py` |
| `app_state` → `objects` (count), `project.name`, `presets.printer`, `plates.{count, current}` | `_send()` | `AppTools.cpp` |
| `plate_slice {plates: "current"}` → `{status: "done" \| "superseded", plates: [{index, outcome, error?}]}`; outcome is `ok`, `error`, `cancelled`, `empty` or `skipped`; an already-sliced plate is `ok` | `slice_problem()` | `PlateTools.cpp`, `RunStatus.cpp` |
| `project_export {format: "sliced_3mf", path, overwrite, plates: "current"}` → `{path, bytes}`; an unsliced plate is written without G-code, so slice first | `_export()` | `ProjectTools.cpp` |
| Script `execute()` runs on a worker thread; `orca.host.ui.*` and `orca.host.tools.*` are allowed there, never on the UI thread or in slicing hooks | whole capability | upstream skill `concurrency.md` |
| `preset_bundle().current_printer_preset().config_value("printer_model")` works off the UI thread; Bambu Lab models start with "Bambu Lab" | `_confirm_printer()` | `PluginHostPresets.cpp` |
| Process grants name the executable, not its arguments; passing `executable=` keeps a Windows grant from becoming an exact command line, also when the arguments are a command-line string (`_winapi.CreateProcess` takes the target from `application_name` first); opening `os.devnull` would be audited, so output goes to pipes | `launch_url()`, `opener_permission()` | `plugin-permissions.md` ("Target matching"), `PluginAuditManager.cpp`, at `8f7fe7b` |
| `explorer.exe <url>` hands a URL to its protocol handler only when the URL is quoted: unquoted, a URL containing `=` (every import link has `path=`) opens a File Explorer window at Documents instead. `subprocess` quotes only arguments with spaces, so Windows gets a command line with every argument quoted | `opener_args()`, `quote_windows_arg()` | Tested on Windows 11 (explorer.exe 10.0.26100.9818), 2026-12-09 |
| No narrower permission exists. `orca.host.ui` has no URL opener (`message`, `create_window`, `create_dock_panel`, `create_progress_dialog`, `push_notification`), and `app_open_web_page` takes only `page`: wiki, youtube, plugin_hub. `tools` is a plain boolean, with no per-command grant. `plater().export_3mf_copy()` writes an unsliced project `.3mf` and only on the UI thread. Re-check this before keeping `tools=True` and the opener grant, and switch if a narrower option appears | `register_capabilities()`; the README's and `orca-cloud.md`'s Permissions sections | `PluginHostUi.cpp`, `PluginHostApp.cpp`; `mcp-tools.md` (`app_open_web_page`); `plugin-permissions.md` ("`tools` is granted only by a JSON `true`"), at `8f7fe7b` |
| `orca.host.plugin.storage()` is read-write without a grant; it is under `orca_plugins/plugin_data/<plugin key>` | `_export()` | upstream skill `packaging.md`, `permissions.md` |
| Renaming the capability (`get_name()`) or the file stem loses users' config and grants | `CAPABILITY_NAME` | upstream skill `anatomy.md` |
| The manifest `name` is only the label shown in File › Plugins. The plugin key is the file stem (local install) or the cloud UUID, and the install folder comes from the file name, so the name can change without losing config, grants or storage | PEP 723 header | upstream skill `SKILL.md` (rule 1), `anatomy.md`, at `8f7fe7b` |
| OrcaCloud uploads `.py` or `.whl` files with a target OS suffix (`_any.py`) from the checkout. The version is the tag without `v`, semver, and higher than the current one. Changelog ≤ 4000 characters; description 100 to 10,000 characters | `release.yml`, `scripts/release_check.py` | OrcaCloud wiki: Publish from GitHub |
