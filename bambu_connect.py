# /// script
# requires-python = ">=3.12"
#
# [tool.orcaslicer.plugin]
# name = "Handoff for Bambu Connect"
# description = "Slices the current plate and opens it in Bambu Connect, ready to print on a Bambu Lab printer."
# author = "Beiri"
# version = "0.1.1"
# ///
"""Handoff for Bambu Connect: an OrcaSlicer plugin.

One Script action, "Send to Bambu Connect", slices the current plate, exports it as a sliced
``.gcode.3mf`` into the plugin's private storage folder, and opens Bambu Connect's import URL::

    bambu-connect://import-file?path=<encoded path>&name=<encoded name>&version=1.0.0

which is how Bambu Lab documents that third-party software hands a job to Bambu Connect
(https://wiki.bambulab.com/en/software/bambu-connect). Bambu Connect then lets the person pick the
printer and start the print.

Slicing and exporting go through ``orca.host.tools`` (the app's own commands), and the import URL is
opened with the platform's URL opener, so the plugin declares exactly two permissions: ``tools`` and
that one opener executable.
"""

from __future__ import annotations

import json
import ntpath
import os
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

import orca

# The capability's name is its identity: presets, the config file and the permission grants refer to
# it. Never rename it after a release.
CAPABILITY_NAME = "Send to Bambu Connect"

# The first OrcaSlicer release whose plugin API has orca.host.tools (slice and export from a plugin).
MIN_ORCASLICER_VERSION = "2.6.0"

URL_SCHEME_VERSION = "1.0.0"  # fixed by Bambu Connect's import-file contract
BAMBU_CONNECT_HELP_URL = "https://wiki.bambulab.com/en/software/bambu-connect"
EXPORT_SUFFIX = ".gcode.3mf"
EXPORTS_FOLDER = "exports"
DEFAULT_PRINT_NAME = "OrcaSlicer print"
BAMBU_PRINTER_MODEL_PREFIX = "bambu lab"

MACOS_OPEN = "/usr/bin/open"
LINUX_XDG_OPEN = "xdg-open"

_JOB_POLL_S = 5  # how long one app_wait blocks, so a cancel is noticed within a few seconds
_OPENER_TIMEOUT_S = 15
_MAX_STEM_LENGTH = 80
_MAX_KEEP_EXPORTS = 100

_DEFAULTS = {
    "warn_non_bambu_printer": True,  # ask before sending when the printer is not a Bambu Lab model
    "keep_exports": 10,  # how many exported files to keep in the storage folder
}

# encodeURIComponent leaves A-Z a-z 0-9 - _ . ! ~ * ' ( ) unescaped; quote() always keeps - _ . ~.
_URI_COMPONENT_SAFE = "!*'()"
_ILLEGAL_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


# --------------------------------------------------------------------------------------------------
# Pure helpers: no host calls, unit-tested outside OrcaSlicer.
# --------------------------------------------------------------------------------------------------


def encode_uri_component(text: str) -> str:
    """Percent-encode ``text`` exactly as JavaScript's ``encodeURIComponent`` does."""
    return urllib.parse.quote(text, safe=_URI_COMPONENT_SAFE)


def build_import_url(path: str | os.PathLike[str], name: str) -> str:
    """The ``bambu-connect://import-file`` URL that makes Bambu Connect import ``path``."""
    return (
        "bambu-connect://import-file"
        f"?path={encode_uri_component(os.fspath(path))}"
        f"&name={encode_uri_component(name)}"
        f"&version={URL_SCHEME_VERSION}"
    )


def safe_stem(name: str | None, max_length: int = _MAX_STEM_LENGTH) -> str:
    """A file name stem that is valid on Windows, macOS and Linux, derived from ``name``."""
    stem = _ILLEGAL_FILENAME_CHARS.sub(" ", name or "")
    stem = " ".join(stem.split()).strip(" .")
    stem = stem[:max_length].rstrip(" .")
    if not stem or stem.split(".")[0].upper() in _WINDOWS_RESERVED_NAMES:
        return DEFAULT_PRINT_NAME
    return stem


def print_name(project_name: str | None, plate_index: int | None, plate_count: int | None) -> str:
    """The job name shown in Bambu Connect: the project name, plus the plate when there are several."""
    name = " ".join((project_name or "").split()) or DEFAULT_PRINT_NAME
    if isinstance(plate_count, int) and plate_count > 1 and isinstance(plate_index, int):
        name = f"{name} - Plate {plate_index + 1}"
    return name


def export_file_name(name: str, now: float | None = None) -> str:
    """A unique-per-second file name for an export of ``name``."""
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(now))
    return f"{safe_stem(name)}-{stamp}{EXPORT_SUFFIX}"


def is_bambu_printer_model(printer_model: str | None) -> bool:
    """True for the ``printer_model`` of Bambu Lab's printer profiles, e.g. "Bambu Lab X1 Carbon"."""
    return (printer_model or "").strip().lower().startswith(BAMBU_PRINTER_MODEL_PREFIX)


def windows_explorer() -> str:
    """Absolute path of explorer.exe, which hands a URL to its registered protocol handler."""
    root = os.environ.get("SYSTEMROOT") or os.environ.get("WINDIR") or "C:\\Windows"
    return ntpath.join(root, "explorer.exe")


def opener_command(url: str, platform: str | None = None) -> list[str]:
    """The argv that opens ``url`` with the platform's default handler."""
    platform = platform or sys.platform
    if platform == "darwin":
        return [MACOS_OPEN, url]
    if platform.startswith("win"):
        return [windows_explorer(), url]
    return [LINUX_XDG_OPEN, url]


def quote_windows_arg(arg: str) -> str:
    """``arg`` in double quotes, escaped by the Microsoft C runtime's command-line rules."""
    arg = re.sub(r'(\\*)"', r'\1\1\\"', arg)  # double the backslashes before a quote, then escape it
    arg = re.sub(r"(\\+)$", r"\1\1", arg)  # and those before the closing quote
    return f'"{arg}"'


def opener_args(url: str, platform: str | None = None) -> list[str] | str:
    """What to pass to ``subprocess.run`` to open ``url``: an argv, or on Windows a command line.

    subprocess quotes only arguments with spaces, but explorer.exe reads an unquoted URL containing
    ``=`` as something other than a URL and opens a folder window instead, so on Windows every
    argument is quoted.
    """
    platform = platform or sys.platform
    argv = opener_command(url, platform)
    if platform.startswith("win"):
        return " ".join(quote_windows_arg(arg) for arg in argv)
    return argv


def opener_permission(platform: str | None = None) -> str:
    """The process target to declare: the opener executable, which the audit hook names on its own."""
    return opener_command("", platform)[0]


def success_message(name: str, platform: str | None = None) -> str:
    """What to tell the user once the import link was handed to Bambu Connect."""
    message = f"Opened “{name}” in Bambu Connect. Choose the printer there and start the print."
    if (platform or sys.platform) == "darwin":
        # Bambu Connect on macOS drops an import link that starts it from closed (seen in 2.6.0-beta.0).
        message += (
            "\n\nIf Bambu Connect was closed, it may open without the job. Once it has finished starting, send again."
        )
    return message


def windows_handler_registered() -> bool:
    """Whether a ``bambu-connect:`` URL handler is registered (Windows only; True elsewhere)."""
    try:
        import winreg
    except ImportError:
        return True
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "bambu-connect"):
            return True
    except OSError:
        return False


def normalize_config(stored: object) -> dict:
    """The stored config merged over the defaults, with unknown or badly typed values replaced."""
    config = dict(_DEFAULTS)
    if not isinstance(stored, dict):
        return config
    warn = stored.get("warn_non_bambu_printer")
    if isinstance(warn, bool):
        config["warn_non_bambu_printer"] = warn
    keep = stored.get("keep_exports")
    if isinstance(keep, int) and not isinstance(keep, bool):
        config["keep_exports"] = min(max(keep, 1), _MAX_KEEP_EXPORTS)
    return config


def prune_exports(folder: Path, keep: int) -> list[Path]:
    """Delete all but the newest ``keep`` exports in ``folder``; return the deleted files."""
    exports = sorted(
        (p for p in folder.glob(f"*{EXPORT_SUFFIX}") if p.is_file()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    deleted = []
    for old in exports[max(keep, 0) :]:
        try:
            old.unlink()
            deleted.append(old)
        except FileNotFoundError:
            pass
    return deleted


def slice_problem(reply: object) -> str | None:
    """Why a ``plate_slice`` reply does not give a sliced plate to export, or None when it does."""
    if not isinstance(reply, dict):
        return "OrcaSlicer gave an unexpected answer to the slice request."
    if reply.get("status") == "superseded":
        return "The project changed while it was slicing. Send it again."
    plates = reply.get("plates") or []
    if not plates:
        return "OrcaSlicer did not slice the current plate."
    plate = plates[0]
    outcome = plate.get("outcome")
    if outcome == "ok":
        return None
    if outcome == "empty":
        return "The current plate has nothing to print. Add a model to it and send again."
    if outcome == "cancelled":
        return "Slicing was cancelled."
    if outcome == "error":
        detail = plate.get("error") or "see the notifications in the 3D view"
        return f"Slicing failed: {detail}"
    return "The current plate could not be sliced."


def launch_url(url: str, platform: str | None = None) -> str | None:
    """Open ``url`` with the platform's opener. Returns None on success, else why it failed.

    Raises PermissionError when the plugin may not start the opener.
    """
    platform = platform or sys.platform
    windows = platform.startswith("win")
    if windows and not windows_handler_registered():
        return "Bambu Connect is not installed (no bambu-connect: link handler is registered)"
    argv = opener_command(url, platform)
    try:
        # executable= names the program explicitly, so the permission grant covers it whatever the URL,
        # also when Windows gets a command line. Output goes to pipes rather than os.devnull, whose
        # opening the permission hook would audit.
        done = subprocess.run(
            opener_args(url, platform),
            executable=argv[0],
            capture_output=True,
            text=True,
            timeout=_OPENER_TIMEOUT_S,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return None  # the opener is still busy handing the URL over, which means it found a handler
    except PermissionError:
        raise
    except OSError as e:
        return f"could not run {argv[0]}: {e}"
    if windows:
        return None  # explorer.exe exits with 1 even when it opened the URL
    if done.returncode != 0:
        detail = (done.stderr or "").strip().splitlines()
        return detail[-1] if detail else f"{argv[0]} exited with code {done.returncode}"
    return None


# --------------------------------------------------------------------------------------------------
# The capability
# --------------------------------------------------------------------------------------------------


class _SendError(Exception):
    """An anticipated failure, reported to the person as a recoverable error."""


class _CancelledError(Exception):
    """The host asked the run to stop."""


class SendToBambuConnect(orca.script.ScriptPluginCapabilityBase):
    """Slice the current plate and open it in Bambu Connect."""

    _cancelled = False

    def get_name(self):
        return CAPABILITY_NAME

    def get_default_config(self):
        return dict(_DEFAULTS)

    def on_cancelled(self):
        # Runs on another thread while execute() is still going: only set a flag. The job wait in
        # _call_tool notices it within _JOB_POLL_S and cancels the running job from the worker.
        self._cancelled = True

    def _config(self) -> dict:
        try:
            stored = json.loads(self.get_config())
        except (AttributeError, TypeError, ValueError):
            stored = {}
        return normalize_config(stored)

    # ---- entry point (the Script worker thread) -------------------------------------------------

    def execute(self):
        self._cancelled = False
        try:
            return self._send(self._config())
        except _CancelledError:
            return orca.ExecutionResult.skipped("Sending to Bambu Connect was cancelled.")
        except _SendError as e:
            return orca.ExecutionResult.failure(orca.PluginResult.RecoverableError, str(e))

    def _send(self, config: dict):
        if getattr(orca.host, "tools", None) is None:
            raise _SendError(
                f"Send to Bambu Connect needs OrcaSlicer {MIN_ORCASLICER_VERSION} (currently the nightly build) "
                "or later, which lets plugins slice and export. Update OrcaSlicer, then send again."
            )
        state = self._call_tool("app_state")
        if not state.get("objects"):
            raise _SendError("The project has no objects. Add a model to the plate and send again.")

        if config["warn_non_bambu_printer"] and not self._confirm_printer(state):
            return orca.ExecutionResult.skipped("Not sent: the selected printer is not a Bambu Lab printer.")

        problem = slice_problem(self._call_tool("plate_slice", {"plates": "current"}))
        if problem:
            raise _SendError(problem)
        self._check_cancelled()

        plates = state.get("plates") or {}
        name = print_name((state.get("project") or {}).get("name"), plates.get("current"), plates.get("count"))
        path = self._export(name, config["keep_exports"])
        self._check_cancelled()

        url = build_import_url(path, name)
        try:
            failure = launch_url(url)
        except PermissionError as e:
            raise _SendError(
                "OrcaSlicer did not allow this plugin to open Bambu Connect. Allow it in File > Plugins > "
                f"Bambu Connect > Permissions, then send again. ({e})"
            ) from e
        if failure:
            raise _SendError(
                f"Bambu Connect did not open: {failure}.\n\nInstall Bambu Connect ({BAMBU_CONNECT_HELP_URL}), "
                f"or import the sliced file in Bambu Connect yourself:\n{path}"
            )
        return orca.ExecutionResult.success(success_message(name), json.dumps({"path": str(path), "url": url}))

    # ---- steps ------------------------------------------------------------------------------------

    def _confirm_printer(self, state: dict) -> bool:
        """True to go on: a Bambu Lab printer, a printer we cannot read, or the person says so."""
        try:
            printer_model = orca.host.preset_bundle().current_printer_preset().config_value("printer_model")
        except Exception:  # presets still loading, or an older host: do not block the send on the check
            return True
        if is_bambu_printer_model(printer_model):
            return True
        preset = (state.get("presets") or {}).get("printer") or printer_model or "the selected printer"
        answer = orca.host.ui.message(
            f"“{preset}” is not a Bambu Lab printer. Bambu Connect only prints on Bambu Lab printers, "
            "and a file sliced for another printer may fail or print incorrectly.\n\nSend it anyway?",
            title=CAPABILITY_NAME,
            buttons="yes_no",
            icon="warning",
        )
        return answer == "yes"

    def _export(self, name: str, keep_exports: int) -> Path:
        folder = Path(orca.host.plugin.storage()) / EXPORTS_FOLDER
        folder.mkdir(parents=True, exist_ok=True)
        # Prune before writing: the new file must survive, since Bambu Connect reads it after we return.
        prune_exports(folder, keep_exports - 1)
        target = folder / export_file_name(name)
        reply = self._call_tool(
            "project_export",
            {"format": "sliced_3mf", "path": str(target), "overwrite": True, "plates": "current"},
        )
        path = Path(reply.get("path") or target)
        try:
            size = path.stat().st_size
        except OSError:
            size = 0
        if size <= 0:
            raise _SendError(f"OrcaSlicer did not write the sliced file to {path}.")
        return path

    # ---- host commands ------------------------------------------------------------------------------

    def _check_cancelled(self):
        if self._cancelled:
            raise _CancelledError()

    def _call_tool(self, name: str, args: dict | None = None) -> dict:
        """Call an OrcaSlicer command and wait for its job, if it outlives the reply budget."""
        tools = orca.host.tools
        self._check_cancelled()
        try:
            reply = tools.call(name, args or {})
            while (
                isinstance(reply, dict) and reply.get("status") in ("running", "blocked_by_dialog") and reply.get("job")
            ):
                job = reply["job"]
                if self._cancelled:
                    self._cancel_job(job)
                    raise _CancelledError()
                reply = tools.call("app_wait", {"for": "job", "job": job, "timeout_s": _JOB_POLL_S})
        except tools.ToolError as e:
            raise _SendError(_describe_tool_error(name, e)) from e
        if not isinstance(reply, dict):
            raise _SendError(f"OrcaSlicer gave an unexpected answer to {name}.")
        return reply

    @staticmethod
    def _cancel_job(job):
        try:
            orca.host.tools.call("job_cancel", {"job": job})
        except Exception:  # best effort: the run is being cancelled anyway
            pass


def _describe_tool_error(tool: str, error: Exception) -> str:
    details = getattr(error, "details", None)
    code = details.get("code") if isinstance(details, dict) else None
    if code == "tools_not_allowed":
        return "OrcaSlicer asked whether this plugin may slice and export for you. Answer Yes, then send again."
    return f"{tool} failed: {error}"


@orca.plugin
class BambuConnectPlugin(orca.base):
    def register_capabilities(self):
        # tools: slice and export through OrcaSlicer's commands. process: only this platform's URL
        # opener, so one grant covers every send.
        orca.request_permissions(tools=True, process=[opener_permission()])
        orca.register_capability(SendToBambuConnect)
