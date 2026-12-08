Send the plate you sliced in OrcaSlicer straight to **Bambu Connect**, and print it on your Bambu Lab printer in one click.

Bambu Lab printers on authorization-control firmware take jobs from other slicers only through Bambu Connect. Without this plugin you export a `.gcode.3mf`, open Bambu Connect and import the file by hand. With it, the **Send to Bambu Connect** action does the following:

1. Slices the current plate, if it isn't sliced already.
2. Exports it as a sliced `.gcode.3mf`.
3. Opens it in Bambu Connect.

In Bambu Connect you choose the printer and start the print.

## Requirements

- **OrcaSlicer 2.6 or later.** Today that means the nightly build. Earlier versions can't slice or export from a plugin.
- **Bambu Connect** installed on the same computer.
- A **Bambu Lab printer profile** selected in OrcaSlicer.

## How to use

1. Subscribe here, then in OrcaSlicer open **File › Plugins**, click **Refresh**, and tick **Activate** for **Handoff for Bambu Connect**.
2. When OrcaSlicer asks for the plugin's permissions, answer **Yes**.
3. Arrange your plate, then run **Send to Bambu Connect**, either from **File › Plugins** or from a **Speed Dial** favorite (open the Speed Dial with Space, search for `bambu`, and click the bookmark icon to pin it).
4. Bambu Connect opens with your job. Choose the printer and print.

## Permissions

The plugin asks for two things. OrcaSlicer's prompt describes everything each grant allows, which is more than the plugin uses:

- **Tools.** The grant covers all of OrcaSlicer's tool commands, the ones AI agents use. The plugin calls only five: `app_state`, `plate_slice`, `project_export` (into its own folder), `app_wait`, and `job_cancel` when you cancel.
- **Process.** The grant lets the plugin start the system's link opener (`/usr/bin/open` on macOS, `explorer.exe` on Windows, `xdg-open` on Linux) with any arguments. The plugin passes it only the `bambu-connect://` link that starts Bambu Connect.

It makes no network connections, and it reads and writes only its own folder in OrcaSlicer's data folder.

These are the smallest grants OrcaSlicer offers for the job today. No OrcaSlicer function lets a plugin open a link without starting a program, and the Tools grant can't be limited to particular commands. If OrcaSlicer adds narrower permissions, the plugin will switch to them. The source is one short Python file, so you can check all of this yourself.

## Settings

Find these under **File › Plugins › Handoff for Bambu Connect › Config**:

- `warn_non_bambu_printer` (on by default): asks before sending a plate sliced for a printer that isn't a Bambu Lab model.
- `keep_exports` (10 by default): how many exported files to keep. Older ones are deleted automatically.

## Help and source code

The plugin is open source under the MIT license: [github.com/Beiri/bambu-connect-plugin](https://github.com/Beiri/bambu-connect-plugin). To report a problem, [open an issue](https://github.com/Beiri/bambu-connect-plugin/issues/new/choose).

This is a community plugin. It isn't made, endorsed or supported by Bambu Lab or the OrcaSlicer project.
