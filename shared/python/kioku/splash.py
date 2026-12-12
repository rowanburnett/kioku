"""Android's launch splash (the app's icon) until the first screen is ready.

Android 12+ shows it until the activity's first frame. Kioku's first frames
were an empty window for about 2.5 s while Python loaded Anki, which looked
like a hang. KiokuActivity holds the splash (holdSplash) until this module
reports the first screen ready: the deck list's page loaded, another first
screen (a deck's overview or the reviewer), or any other window (the profile
list, the safe-mode question, an error) shown, which must not wait behind
the splash. The activity lets it go after 12 s regardless.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger("kioku.splash")

_done: list[bool] = []


def install() -> None:
    import kioku_platform as platform

    if not hasattr(platform, "splash_done"):
        return
    from aqt import gui_hooks

    gui_hooks.deck_browser_did_render.append(_deck_list_rendered)
    gui_hooks.state_did_change.append(_state_changed)


def install_window_filter(app: Any) -> None:
    """Another window at start-up: the splash goes at once."""
    import kioku_platform as platform

    if not hasattr(platform, "splash_done"):
        return
    from aqt.qt import QEvent, QObject

    class Filter(QObject):
        def eventFilter(self, obj: Any, evt: Any) -> bool:
            import aqt

            if _done:
                app.removeEventFilter(self)
            elif (
                evt is not None
                and evt.type() == QEvent.Type.Show
                and getattr(obj, "isWindow", lambda: False)()
                and obj is not aqt.mw
                and obj.windowType().name not in ("ToolTip", "Popup")
            ):
                done()
            return False

    app._kioku_splash_filter = Filter(app)
    app.installEventFilter(app._kioku_splash_filter)


def _deck_list_rendered(deck_browser: Any) -> None:
    if _done:
        return
    from aqt.qt import QTimer

    # Anki has set the page; the splash goes once it has loaded (eval waits
    # for that), a moment later for its first paint
    try:
        deck_browser.web.evalWithCallback("0", lambda _: QTimer.singleShot(50, done))
    except Exception:
        logger.exception("splash")
        done()


def _state_changed(new: str, old: str) -> None:
    if new in ("overview", "review"):
        from aqt.qt import QTimer

        QTimer.singleShot(300, done)


def done() -> None:
    if _done:
        return
    _done.append(True)
    import kioku_platform as platform

    try:
        platform.splash_done()
    except Exception:
        logger.exception("splash")
