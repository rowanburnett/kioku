"""Android: Keep running in the background. Qt for Android stops its main
event loop once Kioku leaves the screen unless QT_BLOCK_EVENT_LOOPS_WHEN_
SUSPENDED is 0 when the QApplication is made, and AnkiConnect answers on
that loop: the option is kept in a file that prepare() reads before Qt. The
package is imported with a stand-in for _kioku_android (KiokuBridge.java)."""

from __future__ import annotations

import importlib
import os
import sys
import types
from pathlib import Path

import pytest

ANDROID = Path(__file__).resolve().parents[2] / "android/python"


@pytest.fixture
def android(tmp_path, monkeypatch):  # type: ignore[no-untyped-def]
    calls: list[tuple[str, dict]] = []
    state = {"running": False}

    def call(method: str, args: str) -> str:
        import json

        calls.append((method, json.loads(args)))
        if method == "backgroundService.state":
            return json.dumps(state["running"])
        return "null"

    native = types.ModuleType("_kioku_android")
    native.call = call  # type: ignore[attr-defined]
    native.set_handler = lambda handler: None  # type: ignore[attr-defined]
    native.set_request_handler = lambda handler: None  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "_kioku_android", native)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("QT_BLOCK_EVENT_LOOPS_WHEN_SUSPENDED", raising=False)
    saved = {k: v for k, v in sys.modules.items() if k == "kioku_platform" or k.startswith("kioku_platform.")}
    for name in saved:
        del sys.modules[name]
    monkeypatch.syspath_prepend(str(ANDROID))

    def load():  # type: ignore[no-untyped-def]
        for name in [k for k in sys.modules if k == "kioku_platform" or k.startswith("kioku_platform.")]:
            del sys.modules[name]
        platform = importlib.import_module("kioku_platform")
        platform.calls = calls
        platform.state = state
        return platform

    yield load
    for name in [k for k in sys.modules if k == "kioku_platform" or k.startswith("kioku_platform.")]:
        del sys.modules[name]
    sys.modules.update(saved)


def test_event_loop_kept_running_after_a_restart(android) -> None:
    platform = android()
    platform._background_event_loop()
    assert "QT_BLOCK_EVENT_LOOPS_WHEN_SUSPENDED" not in os.environ
    assert platform.keep_running_in_background_status() == "off"
    platform.keep_running_in_background(True)
    assert ("backgroundService", {"on": True}) in platform.calls
    platform.state["running"] = True
    # Qt has read the variable already: only the next start keeps its loop
    assert platform.keep_running_in_background_status() == "restart"

    platform = android()  # next start
    platform._background_event_loop()
    assert os.environ["QT_BLOCK_EVENT_LOOPS_WHEN_SUSPENDED"] == "0"
    platform.keep_running_in_background(True)  # apply_background at start
    assert platform.keep_running_in_background_status() == "on"
    platform.state["running"] = False  # the notification's Stop
    assert platform.keep_running_in_background_status() == "stopped"

    platform.keep_running_in_background(False)
    assert platform.keep_running_in_background_status() == "off"
    os.environ.pop("QT_BLOCK_EVENT_LOOPS_WHEN_SUSPENDED")
    platform = android()
    platform._background_event_loop()
    assert "QT_BLOCK_EVENT_LOOPS_WHEN_SUSPENDED" not in os.environ


def test_runs_first_in_prepare() -> None:
    import ast

    source = (ANDROID / "kioku_platform/__init__.py").read_text()
    prepare = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "prepare")
    first = prepare.body[1].value  # after the docstring
    assert isinstance(first, ast.Call) and first.func.id == "_background_event_loop"
