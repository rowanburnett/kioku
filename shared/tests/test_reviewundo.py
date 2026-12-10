"""kioku.reviewundo: an Undo button above Edit in the review bottom bar,
greyed out when there's nothing to undo."""

from __future__ import annotations

import types

from anki.lang import set_lang
from aqt.reviewer import ReviewerBottomBar

from kioku import reviewundo

set_lang("en")  # tr.undo_undo()


class Web:
    def __init__(self) -> None:
        self.scripts: list[str] = []

    def eval(self, js: str) -> None:
        self.scripts.append(js)


def _mw(monkeypatch, can_undo: bool, state: str = "review"):  # type: ignore[no-untyped-def]
    import aqt

    info = types.SimpleNamespace(can_undo=can_undo, undo_text="Undo Answer Card" if can_undo else "Undo")
    mw = types.SimpleNamespace(state=state, col=object(), bottomWeb=Web(), undo_actions_info=lambda: info)
    monkeypatch.setattr(aqt, "mw", mw, raising=False)
    return mw


def test_button_follows_the_undo_state(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch, can_undo=True)
    reviewundo.update()
    assert mw.bottomWeb.scripts[-1].endswith('("Undo", true, "Undo Answer Card");')
    mw = _mw(monkeypatch, can_undo=False)
    reviewundo.update()
    assert mw.bottomWeb.scripts[-1].endswith('("Undo", false, "Undo");')


def test_only_while_reviewing(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = _mw(monkeypatch, can_undo=True, state="overview")
    reviewundo.update()
    assert mw.bottomWeb.scripts == []


def test_tap_undoes_from_the_bottom_bar_only(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import aqt.operations.collection

    _mw(monkeypatch, can_undo=True)
    calls: list[object] = []
    monkeypatch.setattr(aqt.operations.collection, "undo", lambda parent: calls.append(parent))
    bar = ReviewerBottomBar.__new__(ReviewerBottomBar)
    assert reviewundo._on_message((False, None), reviewundo.COMMAND, bar) == (True, None)
    assert len(calls) == 1
    # another page can't undo through it
    assert reviewundo._on_message((False, None), reviewundo.COMMAND, object()) == (False, None)
    assert reviewundo._on_message((False, None), "edit", bar) == (False, None)
    assert len(calls) == 1


def test_nothing_to_undo_does_nothing(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import aqt.operations.collection

    _mw(monkeypatch, can_undo=False)
    calls: list[object] = []
    monkeypatch.setattr(aqt.operations.collection, "undo", lambda parent: calls.append(parent))
    bar = ReviewerBottomBar.__new__(ReviewerBottomBar)
    assert reviewundo._on_message((False, None), reviewundo.COMMAND, bar) == (True, None)
    assert calls == []
