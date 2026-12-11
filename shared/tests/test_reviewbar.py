"""kioku.reviewbar: the phone-style review screen (AnkiDroid's layout)."""

from __future__ import annotations

import json
import os
import types

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from anki.lang import set_lang
from aqt.qt import QApplication, QMenuBar
from aqt.reviewer import ReviewerBottomBar
from aqt.toolbar import TopToolbar

from kioku import reviewbar

set_lang("en")
app = QApplication.instance() or QApplication([])


class Web:
    def __init__(self) -> None:
        self.scripts: list[str] = []
        self.adjusted = 0

    def eval(self, js: str) -> None:
        self.scripts.append(js)

    def adjustHeightToFit(self) -> None:
        self.adjusted += 1


def _mw(monkeypatch, state="review", can_undo=False, flag=0, meta=None):  # type: ignore[no-untyped-def]
    import aqt

    monkeypatch.setattr(reviewbar.sys, "platform", "android")
    info = types.SimpleNamespace(can_undo=can_undo, undo_text="Undo Answer Card")
    card = types.SimpleNamespace(user_flag=lambda: flag)
    v3 = types.SimpleNamespace(counts=lambda: (1, [0, 4, 62]))
    calls: list[tuple] = []
    reviewer = types.SimpleNamespace(
        card=card, _v3=v3,
        showContextMenu=lambda: calls.append(("more",)),
        set_flag_on_current_card=lambda i: calls.append(("flag", i)),
    )
    mw = types.SimpleNamespace(
        state=state, col=types.SimpleNamespace(conf={"dueCounts": True}),
        pm=types.SimpleNamespace(meta=meta if meta is not None else {}),
        reviewer=reviewer, toolbarWeb=Web(), fullscreen=False,
        form=types.SimpleNamespace(menubar=QMenuBar()),
        undo_actions_info=lambda: info,
        moveToState=lambda s: calls.append(("state", s)),
        onEditCurrent=lambda: calls.append(("edit",)),
        calls=calls,
    )
    monkeypatch.setattr(aqt, "mw", mw, raising=False)
    return mw


def _last_state(mw):  # type: ignore[no-untyped-def]
    js = mw.toolbarWeb.scripts[-1]
    return json.loads(js[js.rindex("(") + 1 : -2])


def test_on_by_default_on_phones_only(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(reviewbar.sys, "platform", "linux")
    assert not reviewbar.wanted({})
    monkeypatch.setattr(reviewbar.sys, "platform", "android")
    assert reviewbar.wanted({}) and not reviewbar.wanted({reviewbar.KEY: False})


def test_review_shows_the_bar_and_hides_the_menu_bar(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch, can_undo=True)
    reviewbar.update()
    state = _last_state(mw)
    assert state["counts"] == [0, 4, 62] and state["current"] == 1
    assert state["can_undo"] and state["undo_text"] == "Undo Answer Card"
    assert mw.form.menubar.maximumHeight() == 0
    assert mw.toolbarWeb.adjusted == 1
    reviewbar.update()  # same bar: not measured again
    assert mw.toolbarWeb.adjusted == 1
    # leaving review: Anki's links and the menu bar again
    mw.state = "deckBrowser"
    reviewbar.update()
    assert mw.toolbarWeb.scripts[-1].endswith("(null);")
    assert mw.form.menubar.maximumHeight() > 0 and mw.toolbarWeb.adjusted == 2


def test_full_screen_keeps_its_menu_bar_handling(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch)
    mw.fullscreen = True
    mw.form.menubar.setFixedHeight(30)
    reviewbar.update()
    assert mw.form.menubar.maximumHeight() == 30


def test_off_leaves_anki_alone(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch, meta={reviewbar.KEY: False})
    reviewbar.update()
    assert mw.toolbarWeb.scripts[-1].endswith("(null);")
    content = types.SimpleNamespace(head="", body="")
    reviewbar._add_to_page(content, TopToolbar.__new__(TopToolbar))
    assert content.head == content.body == ""


def test_pages_get_the_bar_and_the_bottom_layout(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    _mw(monkeypatch)
    top = types.SimpleNamespace(head="", body="")
    reviewbar._add_to_page(top, TopToolbar.__new__(TopToolbar))
    assert 'id="kioku-review-bar"' in top.body and reviewbar.CLASS in top.head
    assert "<script>" in top.body  # reviewing already: shown at once
    bottom = types.SimpleNamespace(head="", body="")
    reviewbar._add_to_page(bottom, ReviewerBottomBar.__new__(ReviewerBottomBar))
    assert reviewbar.PHONE_CLASS in bottom.head and bottom.body == ""
    other = types.SimpleNamespace(head="", body="")
    reviewbar._add_to_page(other, object())
    assert other.head == other.body == ""


def test_buttons(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import aqt.operations.collection

    mw = _mw(monkeypatch, can_undo=True)
    undone: list[object] = []
    monkeypatch.setattr(aqt.operations.collection, "undo", lambda parent: undone.append(parent))
    bar = TopToolbar.__new__(TopToolbar)
    for name in ("undo", "edit", "more", "back"):
        assert reviewbar._on_message((False, None), reviewbar.PREFIX + name, bar) == (True, None)
    assert undone == [mw]
    assert mw.calls == [("edit",), ("more",), ("state", "deckBrowser")]
    # only from the top bar, only while reviewing
    reviewbar._on_message((False, None), reviewbar.PREFIX + "edit", object())
    mw.state = "overview"
    reviewbar._on_message((False, None), reviewbar.PREFIX + "edit", bar)
    assert mw.calls.count(("edit",)) == 1
    assert reviewbar._on_message((False, None), "decks", bar) == (False, None)
