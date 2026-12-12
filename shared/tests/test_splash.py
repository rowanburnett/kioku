"""kioku.splash: Android's launch splash stays until the first screen is
ready, and goes at once for any other window at start-up."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from aqt.qt import QApplication, QDialog, QWidget, Qt

from kioku import splash

app = QApplication.instance() or QApplication([])


@pytest.fixture
def released(platform, monkeypatch):  # type: ignore[no-untyped-def]
    calls: list[bool] = []
    monkeypatch.setattr(platform, "splash_done", lambda: calls.append(True), raising=False)
    monkeypatch.setattr(splash, "_done", [])
    return calls


class Web:
    def evalWithCallback(self, js, cb):  # type: ignore[no-untyped-def]
        cb(0)


def _wait() -> None:
    from aqt.qt import QEventLoop, QTimer

    loop = QEventLoop()
    QTimer.singleShot(400, loop.quit)
    loop.exec()


def test_deck_list_loaded_releases_it_once(released) -> None:  # type: ignore[no-untyped-def]
    import types

    browser = types.SimpleNamespace(web=Web())
    splash._deck_list_rendered(browser)
    _wait()
    splash._deck_list_rendered(browser)  # a refresh later
    _wait()
    assert released == [True]


def test_other_first_screens(released) -> None:  # type: ignore[no-untyped-def]
    splash._state_changed("deckBrowser", "startup")  # waits for the list
    _wait()
    assert released == []
    splash._state_changed("review", "startup")
    _wait()
    assert released == [True]


def test_another_window_releases_it_at_once(released, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import aqt

    main = QWidget()
    monkeypatch.setattr(aqt, "mw", main, raising=False)
    splash.install_window_filter(app)
    main.show()  # the main window: not a reason
    tip = QWidget(None, Qt.WindowType.ToolTip)
    tip.show()  # nor a tooltip ("Collection sync complete")
    app.processEvents()
    assert released == []
    dialog = QDialog()
    dialog.show()  # the profile list, a question
    app.processEvents()
    assert released == [True]
    for w in (main, tip, dialog):
        w.close()


def test_nothing_without_the_platform_call(platform, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    assert not hasattr(platform, "splash_done")  # iOS, Termux, the web
    monkeypatch.setattr(splash, "_done", [])
    splash.install()
    splash.install_window_filter(app)
    splash.done()  # no platform call: nothing to do, no error
