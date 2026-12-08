"""A minimal stand-in for OrcaSlicer's built-in ``orca`` module, for running the plugin's tests.

It models only what bambu_connect.py uses. ``reset()`` restores a clean host for each test; tests then
script ``host.tools``, ``host.ui`` and the printer preset.
"""

from __future__ import annotations

import enum
import types
from dataclasses import dataclass


class PluginResult(enum.Enum):
    Success = 0
    Skipped = 1
    RecoverableError = 2
    FatalError = 3


@dataclass
class ExecutionResult:
    status: PluginResult
    message: str = ""
    data: str = ""

    @staticmethod
    def success(message="", data=""):
        return ExecutionResult(PluginResult.Success, message, data)

    @staticmethod
    def skipped(message=""):
        return ExecutionResult(PluginResult.Skipped, message)

    @staticmethod
    def failure(status, message, data=""):
        return ExecutionResult(status, message, data)


class PythonPluginBase:
    _stored_config = "{}"

    def get_config(self):
        return self._stored_config

    def save_config(self, config):
        self._stored_config = config
        return True

    def get_default_config(self):
        return {}


class ScriptPluginCapabilityBase(PythonPluginBase):
    pass


script = types.SimpleNamespace(ScriptPluginCapabilityBase=ScriptPluginCapabilityBase)


class base:  # noqa: N801 - mirrors orca.base
    def register_capabilities(self):
        pass


registered_plugins = []
registered_capabilities = []
requested_permissions = []


def plugin(cls):
    registered_plugins.append(cls)
    return cls


def register_capability(cls):
    registered_capabilities.append(cls)


def request_permissions(**kwargs):
    requested_permissions.append(kwargs)


class ToolError(Exception):
    def __init__(self, message, details=None):
        super().__init__(message)
        self.details = details


class FakeTools:
    """Answers ``call(name, args)`` from ``handlers``: a value, a list of values (one per call), an
    exception to raise, or a callable taking the args."""

    ToolError = ToolError

    def __init__(self):
        self.calls = []
        self.handlers = {}

    def call(self, name, args=None):
        self.calls.append((name, args))
        if name not in self.handlers:
            raise ToolError(f"no such tool in the fake: {name}", {"code": "unknown_tool"})
        handler = self.handlers[name]
        if isinstance(handler, list):
            handler = handler.pop(0)
        result = handler(args) if callable(handler) else handler
        if isinstance(result, BaseException):
            raise result
        return result

    def names(self):
        return [name for name, _ in self.calls]


class FakeUi:
    def __init__(self):
        self.messages = []
        self.answer = "yes"

    def message(self, text, title="OrcaSlicer", buttons="ok", icon="info"):
        self.messages.append({"text": text, "title": title, "buttons": buttons, "icon": icon})
        return self.answer


class FakePreset:
    def __init__(self, values):
        self.values = values

    def config_value(self, key):
        return self.values.get(key)


class FakePresetBundle:
    def __init__(self, printer_model):
        self.printer = FakePreset({"printer_model": printer_model})

    def current_printer_preset(self):
        return self.printer


host = types.SimpleNamespace()


def reset(storage_dir, printer_model="Bambu Lab X1 Carbon"):
    """Give the host a fresh state and return it."""
    host.tools = FakeTools()
    host.ui = FakeUi()
    host.plugin = types.SimpleNamespace(storage=lambda: str(storage_dir))
    host.bundle = FakePresetBundle(printer_model)
    host.preset_bundle = lambda: host.bundle
    requested_permissions.clear()
    registered_capabilities.clear()
    return host
