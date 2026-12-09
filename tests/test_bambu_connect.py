from __future__ import annotations

import json
import os
import subprocess
import urllib.parse

import pytest

import bambu_connect as bc
import fake_orca
from fake_orca import PluginResult, ToolError

# --------------------------------------------------------------------------------------------------
# URL building
# --------------------------------------------------------------------------------------------------


def _query(url):
    scheme_and_path, _, query = url.partition("?")
    assert scheme_and_path == "bambu-connect://import-file"
    return dict(urllib.parse.parse_qsl(query, strict_parsing=True))


def test_import_url_matches_bambu_example():
    # The example in Bambu Lab's wiki.
    url = bc.build_import_url("/tmp/cube.gcode.3mf", "Cube")
    assert url == "bambu-connect://import-file?path=%2Ftmp%2Fcube.gcode.3mf&name=Cube&version=1.0.0"


def test_import_url_round_trips_windows_path_with_spaces_and_unicode():
    path = "C:\\Users\\Zoë Smith\\AppData\\Roaming\\OrcaSlicer\\exports\\Benchy (v2).gcode.3mf"
    query = _query(bc.build_import_url(path, "Benchy"))
    assert query == {"path": path, "name": "Benchy", "version": "1.0.0"}


def test_import_url_escapes_query_delimiters_in_name():
    url = bc.build_import_url("/tmp/a.gcode.3mf", "A&B=C #1 ?")
    assert "&name=A%26B%3DC%20%231%20%3F&" in url
    assert _query(url)["name"] == "A&B=C #1 ?"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("abc-_.!~*'()", "abc-_.!~*'()"),  # encodeURIComponent's unreserved set
        ("a b/c:d", "a%20b%2Fc%3Ad"),
        ("é", "%C3%A9"),
    ],
)
def test_encode_uri_component_matches_javascript(text, expected):
    assert bc.encode_uri_component(text) == expected


# --------------------------------------------------------------------------------------------------
# Names
# --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Benchy", "Benchy"),
        ('a<b>c:d"e/f\\g|h?i*j', "a b c d e f g h i j"),
        ("  lots   of\tspace  ", "lots of space"),
        ("trailing dots...", "trailing dots"),
        ("", bc.DEFAULT_PRINT_NAME),
        (None, bc.DEFAULT_PRINT_NAME),
        ("///", bc.DEFAULT_PRINT_NAME),
        ("CON", bc.DEFAULT_PRINT_NAME),
        ("lpt1.txt", bc.DEFAULT_PRINT_NAME),
        ("x" * 200, "x" * 80),
    ],
)
def test_safe_stem(name, expected):
    assert bc.safe_stem(name) == expected


def test_print_name_adds_plate_only_with_several_plates():
    assert bc.print_name("Benchy", 0, 1) == "Benchy"
    assert bc.print_name("Benchy", 2, 3) == "Benchy - Plate 3"
    assert bc.print_name("", None, None) == bc.DEFAULT_PRINT_NAME


def test_export_file_name():
    name = bc.export_file_name("My: part", now=0)
    assert name.startswith("My part-")
    assert name.endswith(".gcode.3mf")


@pytest.mark.parametrize(
    ("model", "expected"),
    [
        ("Bambu Lab X1 Carbon", True),
        ("Bambu Lab A1 mini", True),
        ("  bambu lab h2d", True),
        ("Prusa MK4", False),
        ("", False),
        (None, False),
    ],
)
def test_is_bambu_printer_model(model, expected):
    assert bc.is_bambu_printer_model(model) is expected


# --------------------------------------------------------------------------------------------------
# Opener and permissions
# --------------------------------------------------------------------------------------------------


def test_opener_command_per_platform(monkeypatch):
    monkeypatch.setenv("SYSTEMROOT", "D:\\Win")
    assert bc.opener_command("u", "darwin") == ["/usr/bin/open", "u"]
    assert bc.opener_command("u", "win32") == ["D:\\Win\\explorer.exe", "u"]
    assert bc.opener_command("u", "linux") == ["xdg-open", "u"]
    assert bc.opener_permission("darwin") == "/usr/bin/open"


@pytest.mark.parametrize("platform", ["win32", "linux"])
def test_success_message_names_the_job(platform):
    assert bc.success_message("Benchy", platform) == (
        "Opened “Benchy” in Bambu Connect. Choose the printer there and start the print."
    )


def test_success_message_on_macos_says_to_send_again_after_a_cold_start():
    message = bc.success_message("Benchy", "darwin")
    assert message.startswith(bc.success_message("Benchy", "linux"))
    assert "was closed" in message
    assert "send again" in message


def test_registration_declares_only_tools_and_this_platforms_opener(host):
    bc.BambuConnectPlugin().register_capabilities()
    assert fake_orca.requested_permissions == [{"tools": True, "process": [bc.opener_permission()]}]
    assert fake_orca.registered_capabilities == [bc.SendToBambuConnect]


def test_capability_name_is_frozen():
    # Renaming the capability loses every user's config and permission grants.
    assert bc.SendToBambuConnect().get_name() == "Send to Bambu Connect"


def test_launch_url_passes_executable_and_reports_failure(launches):
    assert bc.launch_url("bambu-connect://x", "darwin") is None
    argv, kwargs = launches.calls[0]
    assert argv == ["/usr/bin/open", "bambu-connect://x"]
    assert kwargs["executable"] == "/usr/bin/open"
    assert kwargs["capture_output"] is True

    launches.returncode = 1
    launches.stderr = "LSOpenURLsWithRole() failed\nNo application knows how to open URL bambu-connect://x\n"
    assert bc.launch_url("bambu-connect://x", "darwin") == "No application knows how to open URL bambu-connect://x"


def test_launch_url_on_windows_checks_handler_and_ignores_exit_code(launches, monkeypatch):
    monkeypatch.setattr(bc, "windows_handler_registered", lambda: False)
    assert "not installed" in bc.launch_url("bambu-connect://x", "win32")
    assert launches.calls == []

    monkeypatch.setattr(bc, "windows_handler_registered", lambda: True)
    monkeypatch.setenv("SYSTEMROOT", "D:\\Win")
    launches.returncode = 1  # explorer.exe's usual exit code
    assert bc.launch_url("bambu-connect://x?a=b", "win32") is None
    ((args, kwargs),) = launches.calls
    assert args == '"D:\\Win\\explorer.exe" "bambu-connect://x?a=b"'
    assert kwargs["executable"] == "D:\\Win\\explorer.exe"


def test_opener_args_quote_the_url_only_on_windows(monkeypatch):
    # explorer.exe opens a folder window instead of the link when the link is unquoted and has "=".
    monkeypatch.setenv("SYSTEMROOT", "D:\\Win")
    url = bc.build_import_url("C:\\Users\\Ann\\Benchy.gcode.3mf", "Benchy")
    assert bc.opener_args(url, "win32") == f'"D:\\Win\\explorer.exe" "{url}"'
    assert bc.opener_args(url, "linux") == ["xdg-open", url]


@pytest.mark.parametrize(
    ("arg", "quoted"),
    [
        ("plain", '"plain"'),
        ("a b", '"a b"'),
        ('say "hi"', '"say \\"hi\\""'),
        ('back\\"slash', '"back\\\\\\"slash"'),
        ("C:\\dir\\", '"C:\\dir\\\\"'),
        ("C:\\dir\\file", '"C:\\dir\\file"'),
    ],
)
def test_quote_windows_arg_follows_the_c_runtime_rules(arg, quoted):
    assert bc.quote_windows_arg(arg) == quoted


def test_launch_url_treats_timeout_as_launched_and_propagates_permission_errors(launches):
    launches.raises = subprocess.TimeoutExpired("open", 15)
    assert bc.launch_url("u", "darwin") is None
    launches.raises = FileNotFoundError("xdg-open")
    assert "could not run xdg-open" in bc.launch_url("u", "linux")
    launches.raises = PermissionError("denied")
    with pytest.raises(PermissionError):
        bc.launch_url("u", "linux")


# --------------------------------------------------------------------------------------------------
# Config and housekeeping
# --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("stored", "expected"),
    [
        ("{}", {"warn_non_bambu_printer": True, "keep_exports": 10}),
        ("not json", {"warn_non_bambu_printer": True, "keep_exports": 10}),
        ("[1, 2]", {"warn_non_bambu_printer": True, "keep_exports": 10}),
        ('{"warn_non_bambu_printer": false, "keep_exports": 3}', {"warn_non_bambu_printer": False, "keep_exports": 3}),
        (
            '{"warn_non_bambu_printer": "no", "keep_exports": true}',
            {"warn_non_bambu_printer": True, "keep_exports": 10},
        ),
        ('{"keep_exports": 0}', {"warn_non_bambu_printer": True, "keep_exports": 1}),
        ('{"keep_exports": 5000}', {"warn_non_bambu_printer": True, "keep_exports": 100}),
    ],
)
def test_config_applies_defaults_on_read(stored, expected):
    capability = bc.SendToBambuConnect()
    capability.save_config(stored)
    assert capability._config() == expected


def test_default_config_is_a_copy():
    capability = bc.SendToBambuConnect()
    capability.get_default_config()["keep_exports"] = 99
    assert capability.get_default_config()["keep_exports"] == 10


def test_prune_exports_keeps_newest(tmp_path):
    for i in range(5):
        f = tmp_path / f"p{i}.gcode.3mf"
        f.write_bytes(b"x")
        os.utime(f, (1000 + i, 1000 + i))
    (tmp_path / "keep.txt").write_text("not an export")
    deleted = bc.prune_exports(tmp_path, 2)
    assert sorted(p.name for p in deleted) == ["p0.gcode.3mf", "p1.gcode.3mf", "p2.gcode.3mf"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["keep.txt", "p3.gcode.3mf", "p4.gcode.3mf"]


@pytest.mark.parametrize(
    ("reply", "fragment"),
    [
        ({"status": "done", "plates": [{"index": 0, "outcome": "ok"}]}, None),
        ({"status": "superseded", "plates": []}, "changed while it was slicing"),
        ({"status": "done", "plates": [{"index": 0, "outcome": "empty"}]}, "nothing to print"),
        ({"status": "done", "plates": [{"index": 0, "outcome": "error", "error": "Out of bed"}]}, "Out of bed"),
        ({"status": "done", "plates": [{"index": 0, "outcome": "cancelled"}]}, "cancelled"),
        ({"status": "done", "plates": [{"index": 0, "outcome": "skipped"}]}, "could not be sliced"),
        ({"status": "done", "plates": []}, "did not slice"),
        ("nonsense", "unexpected"),
    ],
)
def test_slice_problem(reply, fragment):
    problem = bc.slice_problem(reply)
    if fragment is None:
        assert problem is None
    else:
        assert fragment in problem


# --------------------------------------------------------------------------------------------------
# The whole action
# --------------------------------------------------------------------------------------------------


@pytest.fixture
def capability(monkeypatch):
    # Platform-independent launches: Windows CI has no Bambu Connect handler registered.
    monkeypatch.setattr(bc, "windows_handler_registered", lambda: True)
    return bc.SendToBambuConnect()


def test_send_slices_exports_and_opens_bambu_connect(host, launches, capability):
    result = capability.execute()

    assert result.status is PluginResult.Success, result.message
    assert host.tools.names() == ["app_state", "plate_slice", "project_export"]
    assert host.tools.calls[1][1] == {"plates": "current"}
    export_args = host.tools.calls[2][1]
    assert export_args["format"] == "sliced_3mf"
    assert export_args["plates"] == "current"
    assert export_args["overwrite"] is True

    data = json.loads(result.data)
    path = data["path"]
    assert path == export_args["path"]
    assert os.path.dirname(path).endswith(os.path.join("storage", "exports"))
    assert os.path.basename(path).startswith("Benchy-")
    assert os.path.getsize(path) > 0

    ((args, kwargs),) = launches.calls
    assert args == bc.opener_args(data["url"])
    assert kwargs["executable"] == bc.opener_permission()
    assert _query(data["url"]) == {"path": path, "name": "Benchy", "version": "1.0.0"}
    assert host.ui.messages == []
    assert result.message == bc.success_message("Benchy")


def test_send_waits_for_running_jobs(host, launches, capability):
    host.tools.handlers["plate_slice"] = {"status": "running", "job": "j1"}
    host.tools.handlers["app_wait"] = [
        {"status": "running", "job": "j1", "note": "Still running; wait again."},
        {"status": "done", "plates": [{"index": 0, "outcome": "ok"}]},
    ]
    result = capability.execute()
    assert result.status is PluginResult.Success, result.message
    assert host.tools.names() == ["app_state", "plate_slice", "app_wait", "app_wait", "project_export"]
    assert host.tools.calls[2][1] == {"for": "job", "job": "j1", "timeout_s": bc._JOB_POLL_S}


def test_cancel_during_a_job_cancels_it(host, launches, capability):
    host.tools.handlers["plate_slice"] = {"status": "running", "job": "j1"}

    def wait(_args):
        capability.on_cancelled()  # the host cancels while we wait
        return {"status": "running", "job": "j1"}

    host.tools.handlers["app_wait"] = wait
    result = capability.execute()
    assert result.status is PluginResult.Skipped
    assert host.tools.names()[-1] == "job_cancel"
    assert launches.calls == []


def test_orcaslicer_without_host_tools_fails_clearly(host, launches, capability):
    # OrcaSlicer 2.5.x has Python plugins but not orca.host.tools.
    del host.tools
    result = capability.execute()
    assert result.status is PluginResult.RecoverableError
    assert "OrcaSlicer 2.6" in result.message
    assert host.ui.messages == []
    assert launches.calls == []


def test_slice_failure_is_a_recoverable_error(host, launches, capability):
    host.tools.handlers["plate_slice"] = {
        "status": "done",
        "plates": [{"index": 0, "outcome": "error", "error": "Boom"}],
    }
    result = capability.execute()
    assert result.status is PluginResult.RecoverableError
    assert "Boom" in result.message
    assert "project_export" not in host.tools.names()
    assert launches.calls == []


def test_empty_project_stops_before_slicing(host, launches, capability):
    host.tools.handlers["app_state"] = {"objects": 0}
    result = capability.execute()
    assert result.status is PluginResult.RecoverableError
    assert host.tools.names() == ["app_state"]


def test_tools_permission_missing_explains_what_to_do(host, launches, capability):
    host.tools.handlers["app_state"] = ToolError("not allowed", {"code": "tools_not_allowed"})
    result = capability.execute()
    assert result.status is PluginResult.RecoverableError
    assert "Answer Yes" in result.message


def test_other_tool_errors_name_the_command(host, launches, capability):
    host.tools.handlers["project_export"] = ToolError("disk full", {"code": "file_not_written"})
    result = capability.execute()
    assert result.status is PluginResult.RecoverableError
    assert result.message == "project_export failed: disk full"


def test_export_that_writes_nothing_is_an_error(host, launches, capability, tmp_path):
    host.tools.handlers["project_export"] = lambda args: {"path": args["path"], "bytes": 0}
    result = capability.execute()
    assert result.status is PluginResult.RecoverableError
    assert "did not write" in result.message
    assert launches.calls == []


def test_non_bambu_printer_asks_and_respects_no(host, launches, capability):
    host.bundle = fake_orca.FakePresetBundle("Prusa MK4")
    host.ui.answer = "no"
    result = capability.execute()
    assert result.status is PluginResult.Skipped
    (message,) = host.ui.messages
    assert message["buttons"] == "yes_no"
    assert "Bambu Lab X1 Carbon 0.4 nozzle" in message["text"]  # names the preset from app_state
    assert "plate_slice" not in host.tools.names()


def test_non_bambu_printer_can_be_sent_anyway(host, launches, capability):
    host.bundle = fake_orca.FakePresetBundle("Prusa MK4")
    host.ui.answer = "yes"
    assert capability.execute().status is PluginResult.Success


def test_non_bambu_warning_can_be_turned_off(host, launches, capability):
    host.bundle = fake_orca.FakePresetBundle("Prusa MK4")
    capability.save_config('{"warn_non_bambu_printer": false}')
    assert capability.execute().status is PluginResult.Success
    assert host.ui.messages == []


def test_unreadable_printer_preset_does_not_block(host, launches, capability):
    def broken():
        raise RuntimeError("presets are loading")

    host.preset_bundle = broken
    assert capability.execute().status is PluginResult.Success


def test_bambu_connect_missing_names_the_exported_file(host, launches, capability, monkeypatch):
    # Missing as each platform detects it: Windows by the registry, others by the opener's exit code.
    monkeypatch.setattr(bc, "windows_handler_registered", lambda: False)
    launches.returncode = 1
    launches.stderr = "No application knows how to open URL"
    result = capability.execute()
    assert result.status is PluginResult.RecoverableError
    assert "Bambu Connect did not open" in result.message
    assert bc.BAMBU_CONNECT_HELP_URL in result.message
    assert host.tools.calls[2][1]["path"] in result.message


def test_denied_opener_permission_is_explained(host, launches, capability):
    launches.raises = PermissionError("process /usr/bin/open denied")
    result = capability.execute()
    assert result.status is PluginResult.RecoverableError
    assert "Permissions" in result.message


def test_old_exports_are_pruned_but_never_the_new_one(host, launches, capability):
    capability.save_config('{"keep_exports": 2}')
    exports = host.plugin.storage()
    folder = os.path.join(exports, "exports")
    os.makedirs(folder)
    for i in range(4):
        f = os.path.join(folder, f"old{i}.gcode.3mf")
        with open(f, "wb") as out:
            out.write(b"x")
        os.utime(f, (1000 + i, 1000 + i))

    result = capability.execute()
    assert result.status is PluginResult.Success
    remaining = sorted(os.listdir(folder))
    assert len(remaining) == 2
    assert "old3.gcode.3mf" in remaining
    assert os.path.basename(json.loads(result.data)["path"]) in remaining


def test_several_plates_name_the_plate(host, launches, capability):
    host.tools.handlers["app_state"] = {
        "objects": 3,
        "project": {"name": "Set"},
        "plates": {"count": 3, "current": 1},
    }
    result = capability.execute()
    assert _query(json.loads(result.data)["url"])["name"] == "Set - Plate 2"
