"""kioku.touchscroll: Qt's lists, tables and read-only text views scroll
with a swipe on phones; editable text keeps dragging to select."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from aqt.qt import (
    QAbstractItemView,
    QApplication,
    QPlainTextEdit,
    QScroller,
    QTableWidget,
    QTextBrowser,
    QTextEdit,
)

from kioku import touchscroll

app = QApplication.instance() or QApplication([])


def shown(widget):  # type: ignore[no-untyped-def]
    f = touchscroll.SwipeScroll()
    app.installEventFilter(f)
    try:
        widget.show()
        app.processEvents()
    finally:
        app.removeEventFilter(f)
    return widget


def test_tables_and_read_only_text_scroll_with_a_swipe() -> None:
    table = shown(QTableWidget(50, 3))
    assert QScroller.hasScroller(table.viewport())
    assert table.verticalScrollMode() == QAbstractItemView.ScrollMode.ScrollPerPixel
    browser = shown(QTextBrowser())
    assert QScroller.hasScroller(browser.viewport())
    read_only = QPlainTextEdit()
    read_only.setReadOnly(True)
    assert QScroller.hasScroller(shown(read_only).viewport())


def test_editable_text_and_opted_out_areas_left_alone() -> None:
    assert not QScroller.hasScroller(shown(QTextEdit()).viewport())
    assert not QScroller.hasScroller(shown(QPlainTextEdit()).viewport())
    table = QTableWidget(5, 2)
    table.setProperty(touchscroll.PROPERTY, True)
    assert not QScroller.hasScroller(shown(table).viewport())


def test_only_on_phones(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(touchscroll, "_filter", None)
    monkeypatch.setattr(touchscroll.sys, "platform", "linux")
    touchscroll.install(app)
    assert touchscroll._filter is None
