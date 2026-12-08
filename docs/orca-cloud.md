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

1. Subscribe here, then in OrcaSlicer open **File › Plugins**, click **Refresh**, and tick **Activate** for Bambu Connect.
2. When OrcaSlicer asks for the plugin's permissions, answer **Yes**.
3. Arrange your plate, then run **Send to Bambu Connect**, either from **File › Plugins** or from a **Speed Dial** button.
4. Bambu Connect opens with your job. Choose the printer and print.

## Permissions

The plugin asks for only two things:

- **Tools**, to slice and export the plate with OrcaSlicer's own Slice and Export commands.
- **Process**, to start one program: the system's link opener (`/usr/bin/open` on macOS, `explorer.exe` on Windows, `xdg-open` on Linux). It opens the `bambu-connect://` link that starts Bambu Connect.

It makes no network connections, and it reads and writes only its own folder in OrcaSlicer's data folder.

## Settings

Find these under **File › Plugins › Bambu Connect › Config**:

- `warn_non_bambu_printer` (on by default): asks before sending a plate sliced for a printer that isn't a Bambu Lab model.
- `keep_exports` (10 by default): how many exported files to keep. Older ones are deleted automatically.

## Help and source code

The plugin is open source under the MIT license: [github.com/Beiri/bambu-connect-plugin](https://github.com/Beiri/bambu-connect-plugin). To report a problem, [open an issue](https://github.com/Beiri/bambu-connect-plugin/issues/new/choose).

This is a community plugin. It isn't made, endorsed or supported by Bambu Lab or the OrcaSlicer project.
