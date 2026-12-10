"""Swipe to scroll in Qt's own lists, tables and text views (Browse's card
list and sidebar, the add-on list, the profile list, Card Info's text, long
messages). Qt's desktop widgets scroll only by dragging their scroll bar, a
few pixels wide on a phone; a swipe selected rows instead. Web pages (deck
list, reviewer, editor) scroll natively already, and Preferences' pages
and tab strips have their own scroller (kioku.windows).

A quick swipe scrolls with momentum; a tap still selects or follows a link
(Qt's scroller passes it on when the finger doesn't move). Text fields that
can be edited are left alone: there a drag selects text and moves the
cursor, as before."""

from __future__ import annotations

import sys

from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QAbstractScrollArea,
    QApplication,
    QPlainTextEdit,
    QScroller,
    QScrollerProperties,
    QTextEdit,
)

PROPERTY = "kioku_no_swipe_scroll"  # add-ons: True on a scroll area keeps Qt's own

_filter: SwipeScroll | None = None


def install(app: QApplication) -> None:
    global _filter
    if sys.platform not in ("android", "ios") or _filter is not None:
        return
    _filter = SwipeScroll(app)
    app.installEventFilter(_filter)


def wanted(area: QAbstractScrollArea) -> bool:
    if area.property(PROPERTY):
        return False
    if isinstance(area, (QTextEdit, QPlainTextEdit)) and not area.isReadOnly():
        return False
    viewport = area.viewport()
    return viewport is not None and not QScroller.hasScroller(viewport)


def enable(area: QAbstractScrollArea) -> None:
    viewport = area.viewport()
    if viewport is None:
        return
    if isinstance(area, QAbstractItemView):
        # per item, a swipe jumped a whole row at a time
        area.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        area.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    QScroller.grabGesture(viewport, QScroller.ScrollerGestureType.LeftMouseButtonGesture)
    scroller = QScroller.scroller(viewport)
    props = scroller.scrollerProperties()
    for metric in (
        QScrollerProperties.ScrollMetric.HorizontalOvershootPolicy,
        QScrollerProperties.ScrollMetric.VerticalOvershootPolicy,
    ):
        props.setScrollMetric(metric, QScrollerProperties.OvershootPolicy.OvershootAlwaysOff)
    scroller.setScrollerProperties(props)


class SwipeScroll(QObject):
    """Gives each scroll area a scroller when it's first shown."""

    def eventFilter(self, obj: QObject | None, evt: QEvent | None) -> bool:
        if (
            evt is not None
            and evt.type() == QEvent.Type.Show
            and isinstance(obj, QAbstractScrollArea)
            and wanted(obj)
        ):
            try:
                enable(obj)
            except Exception:
                import logging

                logging.getLogger("kioku.touchscroll").exception("swipe scrolling")
        return False
