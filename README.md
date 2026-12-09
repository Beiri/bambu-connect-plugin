# Handoff for Bambu Connect

An [OrcaSlicer](https://www.orcaslicer.com) plugin that sends the plate you sliced straight to
[Bambu Connect](https://wiki.bambulab.com/en/software/bambu-connect), so you can print it on a Bambu
Lab printer in one click.

Bambu Lab printers running authorization-control firmware accept jobs from third-party slicers only
through Bambu Connect. Without this plugin you export a `.gcode.3mf`, open Bambu Connect and import the
file by hand. With it, one **Send to Bambu Connect** action does the following:

1. Slices the current plate, if it isn't sliced already.
2. Exports the plate as a sliced `.gcode.3mf`.
3. Opens the file in Bambu Connect, using the `bambu-connect://import-file` link that Bambu Lab
   documents for third-party software.

In Bambu Connect you then choose the printer and start the print.

## Requirements

- **OrcaSlicer 2.6 or later**, which today means the nightly build. The plugin slices and exports
  through the plugin API's `orca.host.tools`, which OrcaSlicer 2.5.x doesn't have. On an older
  version the action stops with a message saying so.
- Bambu Connect installed on the same computer. It runs on Windows and macOS, and on Linux where
  Bambu Lab ships a build.
- A Bambu Lab printer profile selected in OrcaSlicer.

The plugin has no dependencies beyond Python's standard library.

## Install

**From OrcaCloud:**

1. Sign in to [Orca Cloud](https://cloud.orcaslicer.com), using the same account in OrcaSlicer.
2. In **Plugin Hub**, open **Handoff for Bambu Connect** and click **Subscribe**.
3. In OrcaSlicer, open **File › Plugins**, click **Refresh**, and tick **Activate** for the plugin.

**From a file:**

1. Download `bambu_connect.py` from the
   [latest release](https://github.com/Beiri/bambu-connect-plugin/releases/latest).
2. In OrcaSlicer, open **File › Plugins**, click the arrow next to **Browse plugins**, and choose
   **Install local plugin**.
3. Select the downloaded `bambu_connect.py`.
4. Tick **Activate** for the plugin.

When the plugin loads, OrcaSlicer asks for the [permissions](#permissions) described below, and asks
again after each update. Read what they allow, then answer **Yes** if you're happy with it.

## Use

1. Select a Bambu Lab printer profile, arrange your plate and pick the plate you want to print.
2. Run **Send to Bambu Connect**, either from **File › Plugins** (select the action, then **Run**) or
   from a favorite in the **Speed Dial**. Pinning the action to the Speed Dial is the quickest way:
   see [below](#pin-it-to-the-speed-dial).
3. Bambu Connect opens with the job. Choose the printer and print.

If the project has several plates, the job is named after the project and the plate, for example
`Benchy - Plate 2`.

### Pin it to the Speed Dial

The Speed Dial is OrcaSlicer's action launcher. A pinned action sits in its favorites bar, one key away.

1. Open the Speed Dial: press **Space** in the main window, or choose **Open Speed Dial** from the
   menu (**File** on macOS, the title-bar menu on Windows and Linux).
2. Type `bambu`. **Send to Bambu Connect** appears under **Plugins**.
3. Click the bookmark icon on its row, or select the row and press **Ctrl+B** (**⌘B** on macOS). The
   action joins the favorites bar at the top of the Speed Dial.

From then on, open the Speed Dial and click the tile, or press **Alt** (**⌥** on macOS) with the number
shown on the tile, for example **Alt+1** for the first favorite. The first time, OrcaSlicer asks
whether to run the plugin. Tick **Don't ask again for this action** to skip that question later.

If **Space** does nothing, a text field or button has the focus: click the 3D view and press it again.
The key can also be turned off in **Preferences**, under **Open the Speed Dial from the keyboard**.
Right-click a favorite to move or unpin it. The bar holds up to 10 favorites.

## Settings

Open **File › Plugins › Handoff for Bambu Connect › Config**.

| Setting | Default | Meaning |
| --- | --- | --- |
| `warn_non_bambu_printer` | `true` | Ask before sending a plate sliced for a printer that isn't a Bambu Lab model. |
| `keep_exports` | `10` | How many exported files to keep. Older ones are deleted automatically, from 1 up to 100. |

Exports are stored in OrcaSlicer's data folder, under
`orca_plugins/plugin_data/bambu_connect/exports/` for a local install. For an OrcaCloud install, the
folder is named after the plugin's OrcaCloud id instead of `bambu_connect`.

## Permissions

OrcaSlicer checks what each plugin may do. This plugin asks for exactly two things. Each grant
allows more than the plugin uses, so the table shows both:

| Permission | What OrcaSlicer's grant allows | What this plugin does with it |
| --- | --- | --- |
| **Tools** | Calling any of OrcaSlicer's tool commands, the ones AI agents use. They can change the project, presets and files, run post-processing scripts, work in the window and answer dialogs, permission prompts included. | Calls five commands: `app_state` (reads the project name, plate and printer), `plate_slice` (slices the current plate), `project_export` (writes the sliced file into the plugin's own storage folder), `app_wait` (waits for a slice or export that takes a while) and `job_cancel` (only when you cancel). |
| **Process**: `/usr/bin/open` (macOS), `explorer.exe` (Windows) or `xdg-open` (Linux) | Starting that program with any arguments. These are the system's openers, so they can open any file, app or link. | Passes it one thing: the `bambu-connect://import-file` link for the file it just exported, which starts Bambu Connect. |

The plugin makes no network connections and doesn't read files outside its own storage folder.
It is one short Python file, [`bambu_connect.py`](bambu_connect.py), so you can check this yourself:
every command goes through `_call_tool()`, and the link is opened by `launch_url()`.

**Why not narrower permissions?** OrcaSlicer (checked against its source on 2026-12-08) has no
smaller grant that does the job:

- Plugins can't open a link without starting a program: no OrcaSlicer function opens an arbitrary
  link, and a process grant can't be limited to particular arguments.
- The Tools grant is all or nothing: it can't be limited to the five commands above. The only way to
  export without it writes an unsliced project, which Bambu Connect doesn't accept.

If OrcaSlicer adds narrower permissions, the plugin will switch to them.

OrcaSlicer asks for these permissions again after every plugin update.

## Troubleshooting

- **"Bambu Connect did not open"**: Bambu Connect isn't installed, or the `bambu-connect:` link isn't
  registered. Install Bambu Connect and try again. The message includes the path of the sliced file,
  so you can still import it by hand in Bambu Connect.
- **Bambu Connect opens, but without the job** (macOS): this happens when Bambu Connect was closed.
  It starts, but drops the file it was asked to import. Once it has finished starting, run **Send to
  Bambu Connect** again. Leaving Bambu Connect open avoids it. This is a Bambu Connect bug, seen in
  version 2.6.0-beta.0, that the plugin can't fix.
- **"OrcaSlicer asked whether this plugin may slice and export for you"**: answer **Yes** in the
  prompt, then run the action again. You can also review the grants in **File › Plugins ›
  Handoff for Bambu Connect › Permissions**.
- **"The current plate has nothing to print"**: the current plate is empty. Select the plate that holds
  your model.
- **Slicing failed**: the message gives OrcaSlicer's reason. Fix the plate as you would before
  printing normally.
- **Anything else**: OrcaSlicer writes plugin errors, with tracebacks, to the `log` folder in its data
  folder (**Help › Show Configuration Folder**). Please attach the relevant lines when you
  [report an issue](https://github.com/Beiri/bambu-connect-plugin/issues/new/choose). For a security
  problem, follow [SECURITY.md](SECURITY.md) instead.

## Development

The plugin is the single file [`bambu_connect.py`](bambu_connect.py). Its PEP 723 header is the
manifest OrcaSlicer reads. The tests run outside OrcaSlicer against a fake `orca` module in
[`tests/fake_orca.py`](tests/fake_orca.py).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

On Windows, the commands differ: see [CONTRIBUTING.md](CONTRIBUTING.md#setup).

To try it in OrcaSlicer without touching your real profile, start OrcaSlicer with a throwaway data
folder (`--datadir /path/to/scratch`), install `bambu_connect.py` as a local plugin, and use
**Reload** in the Plugins window after each change. See [CONTRIBUTING.md](CONTRIBUTING.md) for the
rules that keep updates safe for users, and for the release process.

[docs/references.md](docs/references.md) lists the official documentation and upstream sources the
plugin is built on, and the contracts it depends on. [CLAUDE.md](CLAUDE.md) and
[.claude/skills/](.claude/skills/) help Claude Code work on the project.

## Disclaimer

This is a community plugin. It is not made, endorsed or supported by Bambu Lab or by the OrcaSlicer
project. "Bambu Lab" and "Bambu Connect" are trademarks of their owner.

## License

[MIT](LICENSE)
