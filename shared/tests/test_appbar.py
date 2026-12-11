"""kioku.appbar: phone-style screens (AnkiDroid's layout) on the deck list,
a deck's overview and in review."""

from __future__ import annotations

import json
import os
import types

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from anki.lang import set_lang

set_lang("en")  # aqt.deckbrowser translates at import

from aqt.deckbrowser import DeckBrowser  # noqa: E402
from aqt.qt import QApplication, QMenuBar, QWidget
from aqt.reviewer import ReviewerBottomBar
from aqt.toolbar import TopToolbar

from kioku import appbar
app = QApplication.instance() or QApplication([])


class Web(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.scripts: list[str] = []
        self.adjusted = 0

    def eval(self, js: str) -> None:
        self.scripts.append(js)

    def adjustHeightToFit(self) -> None:
        self.adjusted += 1


def _mw(monkeypatch, state="review", can_undo=False, flag=0, meta=None):  # type: ignore[no-untyped-def]
    import aqt

    monkeypatch.setattr(appbar.sys, "platform", "android")
    monkeypatch.setattr(appbar, "update_soon", appbar.update)
    info = types.SimpleNamespace(can_undo=can_undo, undo_text="Undo Answer Card")
    card = types.SimpleNamespace(user_flag=lambda: flag)
    v3 = types.SimpleNamespace(counts=lambda: (1, [0, 4, 62]))
    calls: list[tuple] = []
    reviewer = types.SimpleNamespace(
        card=card, _v3=v3,
        showContextMenu=lambda: calls.append(("review menu",)),
        set_flag_on_current_card=lambda i: calls.append(("flag", i)),
    )
    decks = types.SimpleNamespace(current=lambda: {"name": "Japanese::Kaishi 1.5k"})
    bottom = Web()
    bottom.show()
    mw = types.SimpleNamespace(
        state=state, col=types.SimpleNamespace(conf={"dueCounts": True}, decks=decks),
        pm=types.SimpleNamespace(meta=meta if meta is not None else {}),
        reviewer=reviewer, toolbarWeb=Web(), bottomWeb=bottom, fullscreen=False,
        form=types.SimpleNamespace(menubar=QMenuBar()),
        undo_actions_info=lambda: info,
        moveToState=lambda s: calls.append(("state", s)),
        onEditCurrent=lambda: calls.append(("edit",)),
        onBrowse=lambda: calls.append(("browse",)),
        onStats=lambda: calls.append(("stats",)),
        on_sync_button_clicked=lambda: calls.append(("sync",)),
        calls=calls,
    )
    monkeypatch.setattr(aqt, "mw", mw, raising=False)
    monkeypatch.setattr(appbar, "_app_menu", lambda mw: calls.append(("app menu",)))
    monkeypatch.setattr(appbar, "_add_menu", lambda mw: calls.append(("add menu",)))
    return mw


def _last_state(mw):  # type: ignore[no-untyped-def]
    js = mw.toolbarWeb.scripts[-1]
    return json.loads(js[js.rindex("(") + 1 : -2])


def test_on_by_default_on_phones_only(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(appbar.sys, "platform", "linux")
    assert not appbar.wanted({})
    monkeypatch.setattr(appbar.sys, "platform", "android")
    assert appbar.wanted({}) and not appbar.wanted({appbar.KEY: False})


def test_review_bar_and_no_menu_bar(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch, can_undo=True)
    appbar.update()
    state = _last_state(mw)
    assert state["screen"] == "review"
    assert state["counts"] == [0, 4, 62] and state["current"] == 1
    assert state["can_undo"] and state["undo_text"] == "Undo Answer Card"
    assert mw.form.menubar.maximumHeight() == 0
    assert mw.toolbarWeb.adjusted == 1
    appbar.update()  # still a bar: not measured again
    assert mw.toolbarWeb.adjusted == 1
    assert not mw.bottomWeb.isHidden()  # Show Answer


def test_deck_list_and_overview(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch, state="deckBrowser")
    appbar.update()
    assert _last_state(mw) == {"screen": "decks", "title": "Decks", "counts": None, "current": -1}
    assert mw.bottomWeb.isHidden()  # the + button instead
    mw.state = "overview"
    appbar.update()
    assert _last_state(mw)["title"] == "Kaishi 1.5k"
    assert not mw.bottomWeb.isHidden()  # Options, Custom Study…
    assert mw.toolbarWeb.adjusted == 1  # a bar all along


def test_other_screens_get_anki_back(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch, state="deckBrowser")
    appbar.update()
    mw.state = "profileManager"
    appbar.update()
    assert mw.toolbarWeb.scripts[-1].endswith("(null);")
    assert mw.toolbarWeb.adjusted == 2 and not mw.bottomWeb.isHidden()
    # the menus stay under ⋮ while the layout is on; off, the menu bar is back
    assert mw.form.menubar.maximumHeight() == 0
    mw.pm.meta[appbar.KEY] = False
    appbar.update()
    assert mw.form.menubar.maximumHeight() > 0


def test_full_screen_keeps_its_menu_bar_handling(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch)
    mw.fullscreen = True
    mw.form.menubar.setFixedHeight(30)
    appbar.update()
    assert mw.form.menubar.maximumHeight() == 30


def test_off_leaves_anki_alone(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch, state="deckBrowser", meta={appbar.KEY: False})
    appbar.update()
    assert mw.toolbarWeb.scripts[-1].endswith("(null);")
    assert not mw.bottomWeb.isHidden()
    for context in (TopToolbar.__new__(TopToolbar), DeckBrowser.__new__(DeckBrowser)):
        content = types.SimpleNamespace(head="", body="")
        appbar._add_to_page(content, context)
        assert content.head == content.body == ""


def test_pages(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    _mw(monkeypatch)
    top = types.SimpleNamespace(head="", body="")
    appbar._add_to_page(top, TopToolbar.__new__(TopToolbar))
    assert 'id="kioku-appbar"' in top.body and appbar.CLASS in top.head
    assert top.body.rstrip().endswith(");</script>")  # on a screen with a bar: shown at once
    bottom = types.SimpleNamespace(head="", body="")
    appbar._add_to_page(bottom, ReviewerBottomBar.__new__(ReviewerBottomBar))
    assert appbar.PHONE_CLASS in bottom.head and bottom.body == ""
    decks = types.SimpleNamespace(head="", body="")
    appbar._add_to_page(decks, DeckBrowser.__new__(DeckBrowser))
    assert appbar.DECKS_CLASS in decks.head
    assert 'id="kioku-app-add"' in decks.body and 'pycmd("opts:" + deck.id)' in decks.body
    assert 'document.body.style.opacity = ""' in decks.body  # Anki's fade after a sync
    other = types.SimpleNamespace(head="", body="")
    appbar._add_to_page(other, object())
    assert other.head == other.body == ""


def _tap(name, context):  # type: ignore[no-untyped-def]
    return appbar._on_message((False, None), appbar.PREFIX + name, context)


def test_review_buttons(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import aqt.operations.collection

    mw = _mw(monkeypatch, can_undo=True)
    undone: list[object] = []
    monkeypatch.setattr(aqt.operations.collection, "undo", lambda parent: undone.append(parent))
    bar = TopToolbar.__new__(TopToolbar)
    for name in ("undo", "edit", "more", "browse", "back"):
        assert _tap(name, bar) == (True, None)
    assert undone == [mw]
    # browse is the deck list's: nothing here
    assert mw.calls == [("edit",), ("review menu",), ("state", "deckBrowser")]
    # only from the top bar
    _tap("edit", object())
    assert mw.calls.count(("edit",)) == 1
    assert appbar._on_message((False, None), "decks", bar) == (False, None)


def test_deck_list_buttons(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch, state="deckBrowser")
    bar = TopToolbar.__new__(TopToolbar)
    for name in ("browse", "stats", "sync", "more", "edit", "back"):
        _tap(name, bar)
    _tap("add", DeckBrowser.__new__(DeckBrowser))  # the + button, on the deck list's page
    _tap("add", object())
    assert mw.calls == [("browse",), ("stats",), ("sync",), ("app menu",), ("add menu",)]
    mw.state = "overview"
    _tap("more", bar)
    _tap("back", bar)
    assert mw.calls[-2:] == [("app menu",), ("state", "deckBrowser")]


def test_deck_rows_study_and_counts_open_the_overview(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch, state="deckBrowser")
    studied: list[int] = []
    monkeypatch.setattr(appbar, "_study", lambda mw, did: studied.append(did))
    page = DeckBrowser.__new__(DeckBrowser)
    assert _tap("study:1787043317572", page) == (True, None)
    assert studied == [1787043317572]
    _tap("study:1", TopToolbar.__new__(TopToolbar))  # only from the deck list's page
    assert studied == [1787043317572]
    decks = types.SimpleNamespace(head="", body="")
    appbar._add_to_page(decks, page)
    assert '"open:" + deck.id' in decks.body and '"kioku:app:study:" + deck.id' in decks.body


def test_back_goes_to_the_deck_list(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import kioku_platform

    from kioku import windows

    mw = _mw(monkeypatch, state="review")
    backgrounded: list[bool] = []
    monkeypatch.setattr(kioku_platform, "move_to_back", lambda: backgrounded.append(True), raising=False)
    windows._go_back()
    mw.state = "overview"
    windows._go_back()
    assert mw.calls == [("state", "deckBrowser"), ("state", "deckBrowser")] and not backgrounded
    mw.state = "deckBrowser"
    windows._go_back()  # the deck list: the app to the background
    assert backgrounded == [True] and len(mw.calls) == 2


def test_deck_list_refreshed_in_place(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from aqt import gui_hooks

    import aqt

    mw = _mw(monkeypatch, state="deckBrowser")
    full: list[object] = []
    monkeypatch.setattr(DeckBrowser, "_DeckBrowser__renderPage", lambda self, offset: full.append(offset))
    appbar._refresh_decks_in_place()
    rendered: list[object] = []
    monkeypatch.setattr(gui_hooks, "deck_browser_did_render", lambda browser: rendered.append(browser))
    answer = [True]
    evals: list[str] = []

    class Web:
        def evalWithCallback(self, js, cb):  # type: ignore[no-untyped-def]
            evals.append(js)
            cb(answer[0])

    browser = DeckBrowser.__new__(DeckBrowser)
    browser.mw, browser.web = mw, Web()
    browser._render_data = types.SimpleNamespace(tree=None, sched_upgrade_required=False)
    tree = ["<tr class=deck id=1><td class=decktd>ASB</td></tr>"]
    browser._renderDeckTree = lambda t: tree[0]
    browser._renderStats = lambda: "<div id=studiedToday>Studied</div>"
    browser._DeckBrowser__renderPage(None)
    assert "kiokuReplaceDecks(" in evals[-1] and "ASB" in evals[-1]
    assert full == [] and rendered == [browser]
    # not the deck list's page (no function): a new page
    answer[0] = False
    browser._DeckBrowser__renderPage(5)
    assert full == [5]
    # an add-on's script in it, another screen, the layout off: a new page
    answer[0] = True
    tree[0] = "<tr><td><script>addon()</script></td></tr>"
    browser._DeckBrowser__renderPage(None)
    tree[0] = "<tr class=deck id=1></tr>"
    mw.state = "overview"
    browser._DeckBrowser__renderPage(None)
    mw.state = "deckBrowser"
    mw.pm.meta[appbar.KEY] = False
    browser._DeckBrowser__renderPage(None)
    assert full == [5, None, None, None] and len(evals) == 2
    assert aqt.mw is mw


def test_wrapped_for_swapping_and_first_draw_with_the_bar(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch, state="startup")
    decks = types.SimpleNamespace(head="", body="<center>Anki</center>")
    appbar._add_to_page(decks, DeckBrowser.__new__(DeckBrowser))
    assert decks.body.startswith('<div id="kioku-decks-content"><center>Anki</center></div>')
    top = types.SimpleNamespace(head="", body="")
    appbar._add_to_page(top, TopToolbar.__new__(TopToolbar))  # before the deck list: its bar
    assert '"screen": "decks"' in top.body and mw._kioku_app_bar_shown is True


def test_install_before_anki_sets_its_language() -> None:
    # patches.apply() runs before Anki has a language: install() must not
    # import modules that translate on import (aqt.deckbrowser), or Kioku
    # closes at start
    import subprocess
    import sys

    here = os.path.dirname(os.path.abspath(__file__))
    code = (
        "import sys; sys.path.append(%r)\n"
        "from kioku import appbar\n"
        "appbar.install()\n"
        "assert 'aqt.deckbrowser' not in sys.modules, 'imported too early'\n"
    ) % os.path.join(here, "..", "python")
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr[-2000:]
