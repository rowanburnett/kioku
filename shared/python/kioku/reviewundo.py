"""Review: an Undo button in the bottom bar, above Edit. Anki undoes an
answer with Ctrl+Z or Edit › Undo, neither of which a phone has at hand
(the menu bar is hidden while reviewing, and with Hide bottom bar it's two
taps away). The button is greyed out when there's nothing to undo and its
tooltip says what it undoes ("Undo Answer Card"). Stacked above Edit, the
bar keeps its width: the rating buttons already fill a phone's."""

from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger("kioku.reviewundo")

COMMAND = "kioku:undo"
BUTTON_ID = "kiokuUndo"

# made once per bottom bar page (Anki sets it again on entering review),
# then only updated
_JS = """
(function (label, enabled, title) {
    let button = document.getElementById(%(id)s);
    if (!button) {
        const cell = document.querySelector("#innertable td.stat");
        if (!cell) {
            return;
        }
        button = document.createElement("button");
        button.id = %(id)s;
        button.onclick = () => pycmd(%(command)s);
        cell.insertBefore(document.createElement("br"), cell.firstChild);
        cell.insertBefore(button, cell.firstChild);
    }
    button.textContent = label;
    button.disabled = !enabled;
    button.title = title;
})
""" % {"id": json.dumps(BUTTON_ID), "command": json.dumps(COMMAND)}


def install() -> None:
    from aqt import gui_hooks

    gui_hooks.reviewer_did_show_question.append(lambda card: update())
    gui_hooks.reviewer_did_show_answer.append(lambda card: update())
    # an edit, a bury or an undo outside the bar changes what can be undone
    gui_hooks.operation_did_execute.append(lambda changes, handler: update())
    gui_hooks.webview_did_receive_js_message.append(_on_message)


def script(label: str, enabled: bool, title: str) -> str:
    return f"{_JS}({json.dumps(label)}, {json.dumps(enabled)}, {json.dumps(title)});"


def update() -> None:
    import aqt
    from aqt import tr

    mw = aqt.mw
    if mw is None or mw.col is None or mw.state != "review":
        return
    try:
        info = mw.undo_actions_info()
        mw.bottomWeb.eval(script(tr.undo_undo(), info.can_undo, info.undo_text))
    except Exception:
        logger.exception("undo button")


def _on_message(handled: tuple[bool, Any], message: str, context: Any) -> tuple[bool, Any]:
    if message != COMMAND:
        return handled
    from aqt.reviewer import ReviewerBottomBar

    if not isinstance(context, ReviewerBottomBar):
        return handled
    import aqt
    from aqt.operations.collection import undo

    if aqt.mw is not None and aqt.mw.undo_actions_info().can_undo:
        undo(parent=aqt.mw)
    return (True, None)
