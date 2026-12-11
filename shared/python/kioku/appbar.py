"""Phone-style screens, after AnkiDroid's (Preferences › Advanced › Phone
layout › Phone-style screens, on by default on phones).

On a phone Anki keeps desktop habits: a menu bar and the Decks / Add /
Browse / Stats / Sync links at the top, small buttons at the bottom, and
its review bar hides Edit and More below ~580 px, which leaves no way to
undo, edit or flag without the menus. Here the menu bar is hidden on the
deck list, a deck's overview and in review, and the top bar becomes an app
bar for the screen:

- deck list: "Decks"; Browse, Stats, Sync (in Anki's sync colours,
  spinning while it syncs) and More, which holds the menu bar's menus.
  The bottom bar's Get Shared / Create Deck / Import File and the Add link
  are a floating + button. A long press on a deck opens its menu (Anki's
  gear, otherwise only on the current deck): rename, options, export,
  delete. Rows are taller, for fingers.
- overview: back to the decks, the deck's name, More (the menus).
- review: back, the card counts, Undo (greyed out when there's nothing to
  undo), Edit, Flag (a menu of the flags; the icon in the card's flag
  colour) and More (Anki's review menu: bury, suspend, card info…). Show
  Answer fills the bottom bar's width, and the rating buttons share it
  equally, taller and in their colours, the next interval in each.

Anki's own pages are extended, not replaced: the bar is added to the top
bar's page and shown by a class on it, so Anki's updates (the sync state)
still reach their elements, and add-ons that change the pages keep working.
"""

from __future__ import annotations

import json
import logging
import sys
from typing import Any

logger = logging.getLogger("kioku.appbar")

KEY = "kioku_phone_layout"
CLASS = "kioku-appbar"  # on the top bar's <html> while the app bar shows
PHONE_CLASS = "kioku-phone-review"  # on the review bottom bar's <html>
DECKS_CLASS = "kioku-phone-decks"  # on the deck list's <html>
PREFIX = "kioku:app:"
# Anki's states with an app bar, and its name for each
SCREENS = {"deckBrowser": "decks", "overview": "overview", "review": "review"}

# Material Symbols (Apache 2.0), 24 px
ICONS = {
    "back": "M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z",
    "undo": "M12.5 8c-2.65 0-5.05.99-6.9 2.6L2 7v9h9l-3.62-3.62c1.39-1.16 3.16-1.88 5.12-1.88 "
    "3.54 0 6.55 2.31 7.6 5.5l2.37-.78C21.08 11.03 17.15 8 12.5 8z",
    "edit": "M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04a1 1 0 0 0 0-1.41l-2.34-2.34"
    "a1 1 0 0 0-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z",
    "flag": "M14.4 6 14 4H5v17h2v-7h5.6l.4 2h7V6z",
    "browse": "M15.5 14h-.79l-.28-.27A6.47 6.47 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 "
    "4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 "
    "14 9.5 11.99 14 9.5 14z",
    "stats": "M5 9.2h3V19H5zM10.6 5h2.8v14h-2.8zm5.6 8H19v6h-2.8z",
    "sync": "M12 4V1L8 5l4 4V6c3.31 0 6 2.69 6 6 0 1.01-.25 1.97-.7 2.8l1.46 1.46A7.93 7.93 0 0 0 20 "
    "12c0-4.42-3.58-8-8-8zm0 14c-3.31 0-6-2.69-6-6 0-1.01.25-1.97.7-2.8L5.24 7.74A7.93 7.93 0 0 0 4 "
    "12c0 4.42 3.58 8 8 8v3l4-4-4-4v3z",
    "more": "M12 8a2 2 0 1 0 0-4 2 2 0 0 0 0 4zm0 2a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm0 6a2 2 0 1 0 0 4 "
    "2 2 0 0 0 0-4z",
    "add": "M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2z",
}
# (name, title, screens it shows on), in the bar's order after the title
BUTTONS = (
    ("undo", "Undo", ("review",)),
    ("edit", "Edit", ("review",)),
    ("flag", "Flag", ("review",)),
    ("browse", "Browse", ("decks",)),
    ("stats", "Stats", ("decks",)),
    ("sync", "Sync", ("decks",)),
    ("more", "More", ("decks", "overview", "review")),
)


def _icon(name: str) -> str:
    return f'<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="{ICONS[name]}"/></svg>'


def _button(name: str, title: str, screens: tuple[str, ...]) -> str:
    classes = " ".join(["kioku-app-icon"] + [f"on-{s}" for s in screens])
    return (
        f'<button id="kioku-app-{name}" class="{classes}" title="{title}" '
        f"aria-label=\"{title}\" onclick='pycmd(\"{PREFIX}{name}\")'>{_icon(name)}</button>"
    )


TOP_CSS = """
#kioku-appbar { display: none; }
html.%(cls)s .header { display: none; }
html.%(cls)s #kioku-appbar {
    display: flex; align-items: center; gap: 2px;
    height: 52px; padding: 0 4px; box-sizing: border-box;
}
#kioku-appbar .kioku-app-icon {
    width: 48px; height: 48px; padding: 12px; margin: 0; box-sizing: border-box; flex: none;
    border: none; border-radius: 24px; background: transparent;
    color: var(--fg, currentColor); fill: currentColor;
    display: none; align-items: center; justify-content: center;
    -webkit-tap-highlight-color: transparent; box-shadow: none;
}
html[data-kioku-screen=decks] #kioku-appbar .on-decks,
html[data-kioku-screen=overview] #kioku-appbar .on-overview,
html[data-kioku-screen=review] #kioku-appbar .on-review { display: inline-flex; }
#kioku-appbar .kioku-app-icon:active { background: var(--canvas-elevated, rgba(127,127,127,.2)); }
#kioku-appbar .kioku-app-icon:disabled { opacity: .35; }
#kioku-appbar .kioku-app-icon svg { display: block; }
#kioku-app-title {
    flex: 1; min-width: 0; padding-left: 12px; font-size: 20px; font-weight: 500;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
html[data-kioku-screen=overview] #kioku-app-title { padding-left: 4px; }
#kioku-app-counts { display: none; flex: 1; padding-left: 8px; font-size: 17px; white-space: nowrap; }
html[data-kioku-screen=review] #kioku-app-counts { display: block; }
html[data-kioku-screen=review] #kioku-app-title { display: none; }
#kioku-app-counts span { margin-right: 10px; }
#kioku-app-counts .new { color: var(--state-new, #3b82f6); }
#kioku-app-counts .learn { color: var(--state-learn, #ef4444); }
#kioku-app-counts .review { color: var(--state-review, #22c55e); }
#kioku-app-counts .current { text-decoration: underline; }
#kioku-app-sync.normal-sync { color: var(--state-new); }
#kioku-app-sync.full-sync { color: var(--state-learn); }
#kioku-app-sync.syncing svg { animation: kioku-spin 1.2s linear infinite; }
@keyframes kioku-spin { to { transform: rotate(-360deg); } }
""" % {"cls": CLASS}

TOP_HTML = (
    '<div id="kioku-appbar">'
    + _button("back", "Decks", ("overview", "review"))
    + '<span id="kioku-app-title"></span><span id="kioku-app-counts"></span>'
    + "".join(_button(*b) for b in BUTTONS)
    + "</div>"
    # Anki keeps the sync state on its own Sync link: copy it to the icon
    + """<script>
(function () {
    function copy() {
        const own = document.getElementById("sync"), icon = document.getElementById("kioku-app-sync");
        const spinner = document.getElementById("sync-spinner");
        if (!own || !icon) return;
        icon.classList.toggle("normal-sync", own.classList.contains("normal-sync"));
        icon.classList.toggle("full-sync", own.classList.contains("full-sync"));
        icon.classList.toggle("syncing", !!spinner && spinner.classList.contains("spin"));
    }
    function watch() {
        const observer = new MutationObserver(copy);
        ["sync", "sync-spinner"].forEach(id => {
            const el = document.getElementById(id);
            if (el) observer.observe(el, {attributes: true, attributeFilter: ["class"]});
        });
        copy();
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", watch);
    else watch();
})();
</script>"""
)

# the bar's state (None: Anki's links)
TOP_UPDATE = """
(function (state) {
    const root = document.documentElement;
    root.classList.toggle(%(cls)s, !!state);
    if (!state) { delete root.dataset.kiokuScreen; return; }
    root.dataset.kiokuScreen = state.screen;
    const title = document.getElementById("kioku-app-title");
    if (title) title.textContent = state.title || "";
    const counts = document.getElementById("kioku-app-counts");
    if (counts) {
        counts.replaceChildren();
        (state.counts || []).forEach((n, i) => {
            const span = document.createElement("span");
            span.className = ["new", "learn", "review"][i] + (i === state.current ? " current" : "");
            span.textContent = n;
            counts.appendChild(span);
        });
    }
    const undo = document.getElementById("kioku-app-undo");
    if (undo) {
        undo.disabled = !state.can_undo;
        undo.title = state.undo_text || "";
    }
    const flag = document.getElementById("kioku-app-flag");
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

DECKS_CSS = """
html.%(cls)s tr.deck td { padding-top: 8px; padding-bottom: 8px; font-size: 18px; }
html.%(cls)s tr.deck:active td { background: rgba(127, 127, 127, .14); }
/* the full width for the list, and long names on a second line rather than
   cut off: Kioku's phone CSS caps the name column at 100vw - 13em, which the
   larger text above made narrow (4 of 13 names cut off on a Pixel 8) */
html.%(cls)s table:has(.decktd), html.%(cls)s table.kioku-decks { width: 100%%; }
html.%(cls)s table:has(.decktd) .decktd, html.%(cls)s table.kioku-decks .decktd {
    max-width: calc(100vw - 200px) !important; width: 100%%;
    white-space: normal; overflow-wrap: anywhere;
}
html.%(cls)s .decktd a.deck { white-space: normal; }
html.%(cls)s #studiedToday { font-size: 16px; }
/* Anki's content, swapped in place on a refresh (kiokuReplaceDecks) */
#kioku-decks-content { display: contents; }
html.%(cls)s tr.deck { -webkit-touch-callout: none; -webkit-user-select: none; user-select: none; }
html.%(cls)s tr.deck a { -webkit-user-drag: none; }
html.%(cls)s body { margin-top: 8px; padding-bottom: 96px; }
/* the drop target for dragging a deck to the top level, a mouse thing */
html.%(cls)s tr.top-level-drag-row td { height: 4px; padding: 0; font-size: 0; line-height: 0; }
#kioku-app-add {
    position: fixed; right: 16px; bottom: 16px; z-index: 10;
    width: 56px; height: 56px; padding: 16px; box-sizing: border-box;
    border: none; border-radius: 16px;
    background: var(--button-primary-bg, #2f6bec); color: #fff; fill: currentColor;
    box-shadow: 0 3px 6px rgba(0,0,0,.3), 0 2px 4px rgba(0,0,0,.2);
    -webkit-tap-highlight-color: transparent;
}
#kioku-app-add:active { filter: brightness(1.15); }
#kioku-app-add svg { display: block; }
""" % {"cls": DECKS_CLASS}

STUDY = "study:"

DECKS_HTML = (
    f"<button id=\"kioku-app-add\" title=\"Add\" aria-label=\"Add\" onclick='pycmd(\"{PREFIX}add\")'>"
    + _icon("add")
    + "</button>"
    # a long press on a deck: its gear's menu. Timed here (the web view's own
    # long press may start a drag or select text instead); the tap that ends
    # it doesn't also open the deck
    + """<script>
(function () {
    const HOLD_MS = 450, SLOP = 10;
    let timer = null, start = null, fired = false;
    function row(e) { return e.target.closest && e.target.closest("tr.deck"); }
    document.addEventListener("touchstart", function (e) {
        clearTimeout(timer);
        fired = false;
        const deck = row(e);
        if (!deck || !deck.id || e.touches.length !== 1) { start = null; return; }
        start = [e.touches[0].clientX, e.touches[0].clientY];
        timer = setTimeout(function () { fired = true; pycmd("opts:" + deck.id); }, HOLD_MS);
    }, {passive: true, capture: true});
    document.addEventListener("touchmove", function (e) {
        if (start && Math.hypot(e.touches[0].clientX - start[0], e.touches[0].clientY - start[1]) > SLOP) {
            clearTimeout(timer);
        }
    }, {passive: true, capture: true});
    document.addEventListener("touchend", function (e) {
        clearTimeout(timer);
        if (fired) e.preventDefault();  // no click
    }, {passive: false, capture: true});
    document.addEventListener("touchcancel", function () { clearTimeout(timer); }, true);
    // a tap: the row studies the deck, its counts open its overview (Anki's
    // name link); the expander and the gear keep theirs
    document.addEventListener("click", function (e) {
        if (fired) { fired = false; e.preventDefault(); e.stopPropagation(); return; }
        const deck = row(e);
        if (!deck || !deck.id || e.shiftKey || e.target.closest("a.collapse, td.opts")) return;
        e.preventDefault();
        e.stopPropagation();
        const cell = e.target.closest("td");
        const counts = cell && !cell.classList.contains("decktd");
        pycmd(counts ? "open:" + deck.id : %(study)s + deck.id);
    }, true);
    document.addEventListener("contextmenu", function (e) { if (row(e)) e.preventDefault(); }, true);
    // a refresh of the deck list already shown (a sync, expanding a deck):
    // the new list in one step instead of a new page, which the web view
    // drew half laid out while loading
    window.kiokuReplaceDecks = function (html) {
        const box = document.getElementById("kioku-decks-content");
        if (!box) return false;
        box.innerHTML = html;
        // as on a new page: Anki fades the page while another window has the
        // focus (mw.fade_out_webview: a sync's progress) and counts on the
        // refresh to undo it; kept, the list stayed greyed out after a sync
        document.body.style.opacity = "";
        if (typeof init === "function") { try { init(); } catch (e) {} }  // deckbrowser.js: dragging
        return true;
    };
})();
</script>""" % {"study": json.dumps(PREFIX + STUDY)}
)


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
    gui_hooks.main_window_did_init.append(_before_first_screen)
    # at once, so the screen is drawn with its bars (the deck list's bottom
    # bar hidden before the list draws); again after the reviewer's hooks
    gui_hooks.state_did_change.append(lambda new, old: update())
    gui_hooks.state_did_change.append(lambda new, old: update_soon())
    gui_hooks.reviewer_did_show_question.append(lambda card: update_soon())
    gui_hooks.reviewer_did_show_answer.append(lambda card: update_soon())
    # an edit, a flag, a bury or an undo changes the counts or what can be
    # undone; after the reviewer's own hook has reloaded the card
    gui_hooks.operation_did_execute.append(lambda changes, handler: update_soon())
    # aqt.deckbrowser translates its labels on import: not before Anki has
    # set up its language (at install it raised and Kioku closed at start)
    gui_hooks.main_window_did_init.append(_refresh_decks_in_place)


def _before_first_screen() -> None:
    """At start-up Anki drew its menu bar, its links and the deck list's
    bottom bar first, and the phone layout replaced them a moment later."""
    import aqt

    mw = aqt.mw
    if mw is None or not _on():
        return
    _menu_bar(mw, hidden=True)
    _bottom_bar(mw, hidden=True)


def _refresh_decks_in_place() -> None:
    """Anki draws the deck list as a new page on every refresh (after a sync,
    expanding a deck, an edit). The web view drew the page while loading it,
    the table before its styles took and without the + button, then
    jumped. When the deck list is shown already its content is swapped in
    place instead; a new page as before if it holds scripts (add-ons) or
    another page is shown."""
    from aqt import gui_hooks
    from aqt.deckbrowser import DeckBrowser, DeckBrowserContent

    original = DeckBrowser._DeckBrowser__renderPage  # type: ignore[attr-defined]
    if getattr(original, "_kioku_in_place", False):
        return

    def render_page(self: Any, offset: int | None) -> None:
        if not _on() or self.mw.state != "deckBrowser" or getattr(self, "_kioku_rendering", False):
            return original(self, offset)
        data = self._render_data
        content = DeckBrowserContent(tree=self._renderDeckTree(data.tree), stats=self._renderStats())
        gui_hooks.deck_browser_will_render_content(self, content)
        body = self._v1_upgrade_message(data.sched_upgrade_required) + self._body % content.__dict__
        if "<script" in body.lower():
            return original(self, offset)

        def done(replaced: Any) -> None:
            if replaced is True:
                gui_hooks.deck_browser_did_render(self)
                return
            self._kioku_rendering = True
            try:
                original(self, offset)
            finally:
                self._kioku_rendering = False

        self.web.evalWithCallback(
            "typeof kiokuReplaceDecks === 'function' && kiokuReplaceDecks(%s)" % json.dumps(body), done
        )

    render_page._kioku_in_place = True  # type: ignore[attr-defined]
    DeckBrowser._DeckBrowser__renderPage = render_page  # type: ignore[attr-defined]


def _add_to_page(web_content: Any, context: Any) -> None:
    if not _on():
        return
    from aqt.deckbrowser import DeckBrowser
    from aqt.reviewer import ReviewerBottomBar
    from aqt.toolbar import TopToolbar

    if isinstance(context, TopToolbar):
        web_content.head += f"<style>{TOP_CSS}</style>"
        web_content.body += TOP_HTML
        # drawn with the bar for its screen, and at start-up (before the deck
        # list) with the deck list's, so Anki's links never show
        state = _state() or _first_state()
        if state is not None:
            web_content.body += f"<script>{TOP_UPDATE}({json.dumps(state)});</script>"
            import aqt

            aqt.mw._kioku_app_bar_shown = True  # measured with it
    elif isinstance(context, ReviewerBottomBar):
        web_content.head += (
            f"<style>{BOTTOM_CSS}</style>"
            f"<script>document.documentElement.classList.add({json.dumps(PHONE_CLASS)});</script>"
        )
    elif isinstance(context, DeckBrowser):
        web_content.head += (
            f"<style>{DECKS_CSS}</style>"
            f"<script>document.documentElement.classList.add({json.dumps(DECKS_CLASS)});</script>"
        )
        # registered before add-ons' hooks: wraps only Anki's content
        web_content.body = f'<div id="kioku-decks-content">{web_content.body}</div>' + DECKS_HTML


# State --------------------------------------------------------------------------


def _screen() -> str | None:
    import aqt

    mw = aqt.mw
    if mw is None or mw.col is None or not _on():
        return None
    return SCREENS.get(mw.state)


def _state() -> dict | None:
    """What the bar shows, or None for Anki's links."""
    import aqt
    from aqt import tr

    screen = _screen()
    if screen is None:
        return None
    mw = aqt.mw
    state: dict[str, Any] = {"screen": screen, "title": "", "counts": None, "current": -1}
    if screen == "decks":
        state["title"] = tr.actions_decks()
    elif screen == "overview":
        try:
            state["title"] = mw.col.decks.current()["name"].split("::")[-1]
        except Exception:
            logger.exception("deck name")
    else:
        state.update(_review_state(mw))
    return state


def _review_state(mw: Any) -> dict:
    from aqt import tr

    state: dict[str, Any] = {"flag_color": ""}
    reviewer = mw.reviewer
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


def _first_state() -> dict | None:
    import aqt
    from aqt import tr

    mw = aqt.mw
    if mw is None or not _on() or mw.state not in ("startup", "deckBrowser"):
        return None
    return {"screen": "decks", "title": tr.actions_decks(), "counts": None, "current": -1}


def redraw(mw: Any) -> None:
    """After the setting changed: the pages again."""
    try:
        mw.toolbar.draw()
        # the screen again, with or without its additions
        mw.moveToState(mw.state)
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
    shown = state is not None
    try:
        mw.toolbarWeb.eval(f"{TOP_UPDATE}({json.dumps(state)});")
        # Anki measures the bar's height when it draws it, for its links
        if getattr(mw, "_kioku_app_bar_shown", None) != shown:
            mw._kioku_app_bar_shown = shown
            mw.toolbarWeb.adjustHeightToFit()
    except Exception:
        logger.exception("app bar")
    # the menus are under ⋮ while the layout is on, on every screen
    _menu_bar(mw, hidden=_on())
    _bottom_bar(mw, hidden=state is not None and state["screen"] == "decks")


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


def _bottom_bar(mw: Any, hidden: bool) -> None:
    """The deck list's bottom bar is the + button. Hidden as a widget, not
    by Anki's hide() (its `hidden` flag outlives show()); kioku.screenedges
    then keeps the window clear of the gesture bar itself."""
    from aqt.qt import QTimer, QWidget

    bar = mw.bottomWeb
    if hidden:
        if not bar.isHidden():
            QWidget.hide(bar)
            mw._kioku_bottom_hidden = True
    elif getattr(mw, "_kioku_bottom_hidden", False):
        mw._kioku_bottom_hidden = False
        QWidget.show(bar)
        # drawn while hidden (the overview's buttons): measured again shown
        QTimer.singleShot(0, bar.adjustHeightToFit)


# Buttons ------------------------------------------------------------------------


def _on_message(handled: tuple[bool, Any], message: str, context: Any) -> tuple[bool, Any]:
    if not message.startswith(PREFIX):
        return handled
    from aqt.deckbrowser import DeckBrowser
    from aqt.toolbar import TopToolbar

    import aqt

    mw = aqt.mw
    screen = _screen()
    action = message[len(PREFIX) :]
    if mw is None or screen is None:
        return (True, None)
    from_page = action == "add" or action.startswith(STUDY)
    if not (isinstance(context, DeckBrowser) if from_page else isinstance(context, TopToolbar)):
        return (True, None)
    try:
        _run(mw, screen, action)
    except Exception:
        logger.exception("app bar %s", action)
    return (True, None)


def _run(mw: Any, screen: str, action: str) -> None:
    if action == "back" and screen in ("overview", "review"):
        mw.moveToState("deckBrowser")
    elif action == "more":
        if screen == "review":
            mw.reviewer.showContextMenu()
        else:
            _app_menu(mw)
    elif screen == "review":
        if action == "undo":
            if mw.undo_actions_info().can_undo:
                from aqt.operations.collection import undo

                undo(parent=mw)
        elif action == "edit":
            mw.onEditCurrent()
        elif action == "flag":
            _flag_menu(mw)
    elif screen == "decks":
        if action == "browse":
            mw.onBrowse()
        elif action == "stats":
            mw.onStats()
        elif action == "sync":
            mw.on_sync_button_clicked()
        elif action == "add":
            _add_menu(mw)
        elif action.startswith(STUDY):
            _study(mw, int(action[len(STUDY) :]))


def _study(mw: Any, deck_id: int) -> None:
    """The deck straight into review: Anki's deck link, then Study Now."""
    from anki.decks import DeckId
    from aqt import tr
    from aqt.operations.deck import set_current_deck
    from aqt.utils import tooltip

    def study(_: Any) -> None:
        mw.col.startTimebox()
        mw.moveToState("review")
        if mw.state == "overview":  # nothing due: Anki's congratulations
            tooltip(tr.studying_no_cards_are_due_yet())

    set_current_deck(parent=mw, deck_id=DeckId(deck_id)).success(study).run_in_background(
        initiator=mw.deckBrowser
    )


def _popup(menu: Any) -> None:
    """At the finger; upwards where it would reach under the gesture bar
    (the + button's menu), which Qt counts as part of the screen."""
    import aqt
    from aqt.qt import QCursor, QPoint

    pos = QCursor.pos()
    mw = aqt.mw
    if mw is not None:
        bottom = mw.mapToGlobal(QPoint(0, mw.height() - mw.contentsMargins().bottom())).y()
        height = menu.sizeHint().height()
        if pos.y() + height > bottom:
            pos = QPoint(pos.x(), max(0, pos.y() - height))
    menu.exec(pos)


def _app_menu(mw: Any) -> None:
    """The hidden menu bar's menus (File, Edit, View, Tools, Help and any an
    add-on added), as submenus."""
    from aqt.qt import QMenu

    menu = QMenu(mw)
    for action in mw.form.menubar.actions():
        if action.menu() is not None and action.isVisible():
            menu.addMenu(action.menu())
    _popup(menu)


def _add_menu(mw: Any) -> None:
    from aqt import tr
    from aqt.qt import QMenu

    deck_browser = mw.deckBrowser
    menu = QMenu(mw)
    menu.addAction(tr.actions_add(), mw.onAddCard)
    menu.addAction(tr.decks_create_deck(), deck_browser._on_create)
    menu.addAction(tr.decks_import_file(), mw.onImport)
    menu.addAction(tr.decks_get_shared(), deck_browser._onShared)
    _popup(menu)


def _flag_menu(mw: Any) -> None:
    from aqt.qt import QMenu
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
    _popup(menu)
