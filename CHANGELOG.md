# Changelog

All notable changes to this plugin are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the plugin uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

When releasing, paste the entry of the new version into the OrcaCloud release notes: OrcaSlicer's
Plugins window shows those notes in its Changelog tab.

## [Unreleased]

### Changed

- On macOS, the success message now says to send again if Bambu Connect was closed and opened without
  the job. Bambu Connect drops a file it is asked to import while it starts up. The README's
  Troubleshooting section explains it.

- The permission docs now explain what each grant allows in general, which commands and link the
  plugin actually uses, and why OrcaSlicer offers no narrower permission for the job today.
- The README now shows how to pin **Send to Bambu Connect** to the Speed Dial and run it from there.
- The plugin is now listed as **Handoff for Bambu Connect** in File › Plugins, so it isn't mistaken for Bambu Lab's own
  app. Settings, permissions and the **Send to Bambu Connect** action are unchanged.

## [0.1.0] - 2026-12-08

### Added

- **Send to Bambu Connect** action: slices the current plate, exports it as a `.gcode.3mf` and opens it
  in Bambu Connect through its `bambu-connect://import-file` link.
- A warning before sending a plate sliced for a printer that is not a Bambu Lab model
  (setting `warn_non_bambu_printer`).
- Old exports are cleaned up automatically, keeping the newest 10 (setting `keep_exports`).
- Clear messages when Bambu Connect is not installed, including the path of the sliced file so it
  can be imported by hand.
- Requires OrcaSlicer 2.6 or later (the nightly build today), whose plugin API can slice and export.
  On older versions the action stops with a message saying so.

[Unreleased]: https://github.com/Beiri/bambu-connect-plugin/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Beiri/bambu-connect-plugin/releases/tag/v0.1.0
