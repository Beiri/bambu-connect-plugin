"""Install the fake ``orca`` module before the plugin is imported, and give each test a fresh host."""

from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

import fake_orca

sys.modules["orca"] = fake_orca

import bambu_connect  # noqa: E402 - must come after the fake orca module is installed


def _project_export(args):
    path = Path(args["path"])
    path.write_bytes(b"PK\x03\x04 sliced plate")
    return {"path": str(path), "bytes": path.stat().st_size}


@pytest.fixture
def host(tmp_path):
    """A host with one Bambu Lab printer, one object on one plate, and working slice and export."""
    h = fake_orca.reset(tmp_path / "storage")
    h.tools.handlers.update(
        {
            "app_state": {
                "objects": 1,
                "project": {"name": "Benchy"},
                "presets": {"printer": "Bambu Lab X1 Carbon 0.4 nozzle"},
                "plates": {"count": 1, "current": 0},
            },
            "plate_slice": {"status": "done", "plates": [{"index": 0, "outcome": "ok"}]},
            "project_export": _project_export,
            "job_cancel": {"cancelled": True},
        }
    )
    return h


@pytest.fixture
def launches(monkeypatch):
    """Record subprocess.run calls instead of opening anything; set ``.returncode``/``.stderr``."""
    record = types.SimpleNamespace(calls=[], returncode=0, stderr="", raises=None)

    def fake_run(argv, **kwargs):
        record.calls.append((argv, kwargs))
        if record.raises is not None:
            raise record.raises
        return types.SimpleNamespace(returncode=record.returncode, stdout="", stderr=record.stderr)

    monkeypatch.setattr(bambu_connect.subprocess, "run", fake_run)
    return record
