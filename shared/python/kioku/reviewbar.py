"""A phone-style review screen, after AnkiDroid's (Preferences › Advanced ›
Review › Phone-style review screen, on by default on phones).

On a phone Anki's review screen keeps desktop habits: the menu bar and the
Decks / Add / Browse / Stats / Sync links stay at the top, and its bottom
bar hides Edit and More below ~580 px, which leaves no way to undo, edit or
flag without the menus. Here, while reviewing:

- the top bar becomes an app bar: back to the decks and the card counts on
  the left; Undo (greyed out when there's nothing to undo), Edit, Flag (a
  menu of the flags, the icon in the card's flag colour) and More (Anki's
  review menu: bury, suspend, options…) on the right;
- the menu bar is hidden (not in full screen, which handles it itself);
- Show Answer fills the bottom bar's width, and the rating buttons share it
  equally, taller and in their colours, the next interval in each.

Anki's own pages are untouched: the bar is added to the top bar's page and
shown by a class on it, so Anki's updates (the sync button) still reach
their elements, and add-ons that change either page keep working."""

from __future__ import annotations

import json
import logging
import sys
from typing import Any

logger = logging.getLogger("kioku.reviewbar")

KEY = "kioku_phone_review_bar"
CLASS = "kioku-review"  # on the top bar's <html> while reviewing
PHONE_CLASS = "kioku-phone-review"  # on the bottom bar's <html>
PREFIX = "kioku:review:"

# Material Symbols (Apache 2.0), 24 px
ICONS = {
    "back": "M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z",
    "undo": "M12.5 8c-2.65 0-5.05.99-6.9 2.6L2 7v9h9l-3.62-3.62c1.39-1.16 3.16-1.88 5.12-1.88 "
    "3.54 0 6.55 2.31 7.6 5.5l2.37-.78C21.08 11.03 17.15 8 12.5 8z",
    "edit": "M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04a1 1 0 0 0 0-1.41l-2.34-2.34"
    "a1 1 0 0 0-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z",
    "flag": "M14.4 6 14 4H5v17h2v-7h5.6l.4 2h7V6z",
    "more": "M12 8a2 2 0 1 0 0-4 2 2 0 0 0 0 4zm0 2a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm0 6a2 2 0 1 0 0 4 "
    "2 2 0 0 0 0-4z",
}
BUTTONS = (("back", "Decks"), ("undo", "Undo"), ("edit", "Edit"), ("flag", "Flag"), ("more", "More"))


def _icon(name: str) -> str:
    return f'<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="{ICONS[name]}"/></svg>'


def _button(name: str, title: str) -> str:
    return (
        f'<button id="kioku-review-{name}" class="kioku-review-icon" title="{title}" '
        f"aria-label=\"{title}\" onclick='pycmd(\"{PREFIX}{name}\")'>{_icon(name)}</button>"
    )


TOP_CSS = """
#kioku-review-bar { display: none; }
html.%(cls)s .header { display: none; }
html.%(cls)s #kioku-review-bar {
    display: flex; align-items: center; gap: 2px;
    height: 52px; padding: 0 4px; box-sizing: border-box;
}
#kioku-review-bar .kioku-review-icon {
    width: 48px; height: 48px; padding: 12px; margin: 0; box-sizing: border-box; flex: none;
    border: none; border-radius: 24px; background: transparent;
    color: var(--fg, currentColor); fill: currentColor;
    display: inline-flex; align-items: center; justify-content: center;
    -webkit-tap-highlight-color: transparent; box-shadow: none;
}
#kioku-review-bar .kioku-review-icon:active { background: var(--canvas-elevated, rgba(127,127,127,.2)); }
#kioku-review-bar .kioku-review-icon:disabled { opacity: .35; }
#kioku-review-bar .kioku-review-icon svg { display: block; }
#kioku-review-counts { flex: 1; padding-left: 8px; font-size: 17px; white-space: nowrap; }
#kioku-review-counts span { margin-right: 10px; }
#kioku-review-counts .new { color: var(--state-new, #3b82f6); }
#kioku-review-counts .learn { color: var(--state-learn, #ef4444); }
#kioku-review-counts .review { color: var(--state-review, #22c55e); }
#kioku-review-counts .current { text-decoration: underline; }
""" % {"cls": CLASS}

TOP_HTML = (
    '<div id="kioku-review-bar">'
    + _button("back", "Decks")
    + '<span id="kioku-review-counts"></span>'
    + "".join(_button(n, t) for n, t in BUTTONS[1:])
    + "</div>"
)

# on: the bar's state (None leaves review)
TOP_UPDATE = """
(function (state) {
    document.documentElement.classList.toggle(%(cls)s, !!state);
    if (!state) return;
    const counts = document.getElementById("kioku-review-counts");
    if (counts) {
        counts.replaceChildren();
        if (state.counts) {
            ["new", "learn", "review"].forEach((kind, i) => {
                const span = document.createElement("span");
                span.className = kind + (i === state.current ? " current" : "");
                span.textContent = state.counts[i];
                counts.appendChild(span);
            });
        }
    }
    const undo = document.getElementById("kioku-review-undo");
    if (undo) {
        undo.disabled = !state.can_undo;
        undo.title = state.undo_text;
    }
    const flag = document.getElementById("kioku-review-flag");
    if (flag) flag.style.color = state.flag_color || "";
})
""" % {"cls": json.dumps(CLASS)}

BOTTOM_CSS = """
html.%(cls)s #outer, html.%(cls)s #innertable { width: 100%%; }
html.%(cls)s #innertable td.stat { display: none; }
html.%(cls)s #middle { width: 100%%; padding: 0 6px; box-sizing: border-box; }
html.%(cls)s #middle > center > table,
html.%(cls)s #middle > table { width: 100%%; table-layout: fixed; border-collapse: separate; border-spacing: 8px 0; }
html.%(cls)s #middle td { padding: 0; }
html.%(cls)s #middle button {
    width: 100%%; min-height: 56px; margin: 6px 0; padding: 6px 2px;
    border-radius: 12px; font-size: 16px; line-height: 1.25;
    box-shadow: none;
}
html.%(cls)s #ansbut .stattxt { display: none; }
/* the next interval inside the button, above its label (Anki floats it above) */
html.%(cls)s #middle button .nobold {
    position: static !important; transform: none !important;
    display: block; margin: 0 0 2px; font-size: 13px; font-weight: normal; opacity: .9;
}
html.%(cls)s #middle button[data-ease] {
    display: flex; flex-direction: column-reverse; align-items: center; justify-content: center;
    color: #fff; border: 1px solid transparent;
}
html.%(cls)s #middle button[data-ease="1"] { background: #c4343a; }
html.%(cls)s #middle button[data-ease="2"] { background: #6b6f7a; }
html.%(cls)s #middle button[data-ease="3"] { background: #23874f; }
html.%(cls)s #middle button[data-ease="4"] { background: #1f6fc4; }
html.%(cls)s #time { display: none; }
""" % {"cls": PHONE_CLASS}


# Setting ----------------------------------------------------------------------


def available() -> bool:
    return sys.platform in ("android", "ios")


def wanted(meta: dict | None) -> bool:
    return available() and bool((meta or {}).get(KEY, True))


def _on() -> bool:
    import aqt

    mw = aqt.mw
    return mw is not None and wanted(getattr(mw.pm, "meta", None))


def install() -> None:
    from aqt import gui_hooks

    gui_hooks.webview_will_set_content.append(_add_to_page)
    gui_hooks.webview_did_receive_js_message.append(_on_message)
    gui_hooks.state_did_change.append(lambda new, old: update_soon())
    gui_hooks.reviewer_did_show_question.append(lambda card: update_soon())
    gui_hooks.reviewer_did_show_answer.append(lambda card: update_soon())
    # an edit, a flag, a bury or an undo changes the counts or what can be
    # undone; after the reviewer's own hook has reloaded the card
    gui_hooks.operation_did_execute.append(lambda changes, handler: update_soon())


def _add_to_page(web_content: Any, context: Any) -> None:
    if not _on():
        return
    from aqt.reviewer import ReviewerBottomBar
    from aqt.toolbar import TopToolbar

    if isinstance(context, TopToolbar):
        web_content.head += f"<style>{TOP_CSS}</style>"
        web_content.body += TOP_HTML
        # a redraw while reviewing (profile change, add-on) keeps the bar
        state = _state()
        if state is not None:
            web_content.body += f"<script>{TOP_UPDATE}({json.dumps(state)});</script>"
    elif isinstance(context, ReviewerBottomBar):
        web_content.head += (
            f"<style>{BOTTOM_CSS}</style>"
            f"<script>document.documentElement.classList.add({json.dumps(PHONE_CLASS)});</script>"
        )


# State --------------------------------------------------------------------------


def _state() -> dict | None:
    """What the bar shows, or None outside review."""
    import aqt
    from aqt import tr

    mw = aqt.mw
    if mw is None or mw.col is None or mw.state != "review" or not _on():
        return None
    reviewer = mw.reviewer
    state: dict[str, Any] = {"counts": None, "current": -1, "flag_color": ""}
    try:
        if reviewer.card is not None and mw.col.conf.get("dueCounts", True):
            current, counts = reviewer._v3.counts()
            state["counts"], state["current"] = list(counts), current
    except Exception:
        logger.exception("review counts")
    info = mw.undo_actions_info()
    state["can_undo"] = info.can_undo
    state["undo_text"] = info.undo_text if info.can_undo else tr.undo_undo()
    card = reviewer.card
    if card is not None and card.user_flag():
        try:
            from aqt.theme import theme_manager

            flag = mw.flags.get_flag(card.user_flag())
            state["flag_color"] = theme_manager.qcolor(flag.icon.color).name()
        except Exception:
            logger.exception("flag colour")
    return state


def redraw(mw: Any) -> None:
    """After the setting changed: both bars' pages again."""
    try:
        mw.toolbar.draw()
        if mw.state == "review":
            # the unanswered card is still first in the queue
            mw.moveToState("review")
    except Exception:
        logger.exception("redraw")
    update_soon()


def update_soon() -> None:
    from aqt.qt import QTimer

    QTimer.singleShot(0, update)


def update() -> None:
    import aqt

    mw = aqt.mw
    if mw is None or not available():
        return
    state = _state()
    reviewing = state is not None
    try:
        mw.toolbarWeb.eval(f"{TOP_UPDATE}({json.dumps(state)});")
        # Anki measures the bar's height when it draws it, for its links
        if getattr(mw, "_kioku_review_bar_shown", None) != reviewing:
            mw._kioku_review_bar_shown = reviewing
            mw.toolbarWeb.adjustHeightToFit()
    except Exception:
        logger.exception("review bar")
    _menu_bar(mw, hidden=reviewing)


def _menu_bar(mw: Any, hidden: bool) -> None:
    """Anki's hide_menubar() and show_menubar() without the latter's
    full-screen handling (kioku.fullscreen), which full screen keeps."""
    from aqt.qt import QWIDGETSIZE_MAX

    if getattr(mw, "fullscreen", False):
        return
    bar = mw.form.menubar
    if hidden:
        bar.setFixedHeight(0)
    elif bar.maximumHeight() == 0:
        bar.setMaximumSize(QWIDGETSIZE_MAX, QWIDGETSIZE_MAX)
        bar.setMinimumSize(0, 0)


# Buttons ------------------------------------------------------------------------


def _on_message(handled: tuple[bool, Any], message: str, context: Any) -> tuple[bool, Any]:
    if not message.startswith(PREFIX):
        return handled
    from aqt.toolbar import TopToolbar

    import aqt

    mw = aqt.mw
    if not isinstance(context, TopToolbar) or mw is None or mw.state != "review":
        return (True, None)
    action = message[len(PREFIX) :]
    try:
        if action == "back":
            mw.moveToState("deckBrowser")
        elif action == "undo":
            if mw.undo_actions_info().can_undo:
                from aqt.operations.collection import undo

                undo(parent=mw)
        elif action == "edit":
            mw.onEditCurrent()
        elif action == "flag":
            _flag_menu(mw)
        elif action == "more":
            mw.reviewer.showContextMenu()
    except Exception:
        logger.exception("review bar %s", action)
    return (True, None)


def _flag_menu(mw: Any) -> None:
    from aqt.qt import QCursor, QMenu
    from aqt.theme import theme_manager

    card = mw.reviewer.card
    if card is None:
        return
    current = card.user_flag()
    menu = QMenu(mw)
    for flag in mw.flags.all():
        action = menu.addAction(theme_manager.icon_from_resources(flag.icon), flag.label)
        action.setCheckable(True)
        action.setChecked(flag.index == current)
        # Anki's: the card's own flag again takes it off
        action.triggered.connect(lambda _=False, index=flag.index: mw.reviewer.set_flag_on_current_card(index))
    menu.exec(QCursor.pos())
