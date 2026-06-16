"""
alphabet.py

Alphabet grid — all 26 letters as cards with a thumbnail skeleton and a status
(mastered / in progress / not started). Filter segment (All / To learn /
Mastered). Clicking a recognizable letter opens Practice.
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QVBoxLayout, QWidget,
)

import config
import curriculum
from storage import (
    LetterProgress, STATUS_IN_PROGRESS, STATUS_MASTERED, STATUS_NOT_STARTED,
)
from ui import theme
from ui.widgets.common import ProgressBar
from ui.widgets.skeleton import HandSkeleton

COLUMNS = 6

_STATUS_TEXT = {
    STATUS_MASTERED: "Mastered",
    STATUS_IN_PROGRESS: "In progress",
    STATUS_NOT_STARTED: "Not started",
}


class LetterCard(QFrame):
    clicked = Signal(str)

    def __init__(self, reference: Callable[[str], object], parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setFixedHeight(196)
        self.setMinimumWidth(120)
        self.setCursor(Qt.PointingHandCursor)
        self._reference = reference
        self._letter = "A"
        self.status = STATUS_NOT_STARTED

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)

        top = QHBoxLayout()
        self._letter_lbl = QLabel("A")
        self._letter_lbl.setStyleSheet("font-size:22px; font-weight:700;")
        self._badge = QLabel()
        self._badge.setFixedSize(22, 22)
        self._badge.setAlignment(Qt.AlignCenter)
        top.addWidget(self._letter_lbl)
        top.addStretch(1)
        top.addWidget(self._badge)
        lay.addLayout(top)

        self._thumb_wrap = QFrame()
        self._thumb_wrap.setObjectName("cardSoft")
        tw = QVBoxLayout(self._thumb_wrap)
        tw.setContentsMargins(4, 4, 4, 4)
        self._skel = HandSkeleton("thumb")
        tw.addWidget(self._skel)
        lay.addWidget(self._thumb_wrap, 1)

        self._status_row = QHBoxLayout()
        self._status_row.setSpacing(6)
        self._status_icon = QLabel()
        self._status_lbl = QLabel("Not started")
        self._status_lbl.setObjectName("statHint")
        self._progress = ProgressBar(0.0, height=4)
        self._progress.setFixedWidth(40)
        self._status_row.addWidget(self._status_icon)
        self._status_row.addWidget(self._status_lbl)
        self._status_row.addStretch(1)
        self._status_row.addWidget(self._progress)
        lay.addLayout(self._status_row)

    def set_progress(self, p: LetterProgress) -> None:
        self._letter = p.letter
        self.status = p.status
        self._letter_lbl.setText(p.letter)
        self._status_lbl.setText(_STATUS_TEXT.get(p.status, "Not started"))

        coords = self._reference(p.letter)
        if p.status == STATUS_MASTERED:
            preset, icon, icon_color = "thumb_soft", "✓", theme.PRIMARY
        elif p.status == STATUS_IN_PROGRESS:
            preset, icon, icon_color = "thumb", "◷", theme.TEXT_MUTED
        else:
            preset, icon, icon_color = "thumb_faint", "○", theme.TEXT_FAINT

        self._skel._cfg = HandSkeleton.PRESETS[preset]
        self._skel.set_coords(coords)

        self._badge.setText("✓" if p.status == STATUS_MASTERED else "")
        self._badge.setStyleSheet(
            f"background:{theme.PRIMARY}; color:white; border-radius:11px; "
            f"font-size:12px; font-weight:700;"
            if p.status == STATUS_MASTERED else "background:transparent;"
        )

        soft = p.status == STATUS_MASTERED
        self._thumb_wrap.setObjectName("cardSoft" if soft else "card")
        self._thumb_wrap.setStyleSheet(
            "" if soft else f"background:{theme.SURFACE_ALT}; border:1px solid {theme.BORDER};"
            f" border-radius:{theme.RADIUS_SM}px;"
        )

        self._status_icon.setText(icon)
        self._status_icon.setStyleSheet(f"color:{icon_color}; font-size:12px;")

        show_bar = p.status == STATUS_IN_PROGRESS
        self._progress.setVisible(show_bar)
        if show_bar:
            self._progress.set_value(p.clean_reps / config.MASTER_CLEAN_REPS)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self._letter)
        super().mouseReleaseEvent(event)


class Alphabet(QWidget):
    practice_letter = Signal(str)

    def __init__(self, reference: Callable[[str], object], parent=None):
        super().__init__(parent)
        self._reference = reference
        self._filter = "all"
        self._cards: dict[str, LetterCard] = {}
        self._progress: dict[str, LetterProgress] = {}

        self.setObjectName("page")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(scroll)

        content = QWidget()
        content.setObjectName("page")
        scroll.setWidget(content)
        root = QVBoxLayout(content)
        root.setContentsMargins(40, 32, 40, 32)
        root.setSpacing(18)

        root.addLayout(self._build_header())

        grid_wrap = QWidget()
        self._grid = QGridLayout(grid_wrap)
        self._grid.setHorizontalSpacing(16)
        self._grid.setVerticalSpacing(16)
        for c in range(COLUMNS):
            self._grid.setColumnStretch(c, 1)

        for letter in curriculum.ALPHABET:
            card = LetterCard(self._reference)
            card.clicked.connect(self._on_card)
            self._cards[letter] = card

        root.addWidget(grid_wrap)
        root.addStretch(1)

    def _build_header(self):
        row = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(2)
        self._eyebrow = QLabel("Level 1 · 0/26 mastered")
        self._eyebrow.setObjectName("eyebrow")
        title = QLabel("The ASL Alphabet")
        title.setObjectName("h1")
        col.addWidget(self._eyebrow)
        col.addWidget(title)
        row.addLayout(col)
        row.addStretch(1)
        row.addWidget(self._build_filter(), alignment=Qt.AlignTop)
        return row

    def _build_filter(self):
        bar = QWidget()
        bar.setObjectName("segmentBar")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(2)

        self._seg_group = QButtonGroup(self)
        self._seg_group.setExclusive(True)
        for key, label in [("all", "All"), ("to_learn", "To learn"),
                           ("mastered", "Mastered")]:
            btn = QPushButton(label)
            btn.setObjectName("segment")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setChecked(key == "all")
            btn.clicked.connect(lambda _=False, k=key: self._set_filter(k))
            self._seg_group.addButton(btn)
            lay.addWidget(btn)
        return bar

    # ------------------------------------------------------------------

    def set_letters(self, letters: list[LetterProgress]) -> None:
        mastered = 0
        for p in letters:
            self._progress[p.letter] = p
            self._cards[p.letter].set_progress(p)
            if p.status == STATUS_MASTERED:
                mastered += 1
        self._eyebrow.setText(f"Level 1 · {mastered}/{len(letters)} mastered")
        self._relayout()

    def _set_filter(self, key: str) -> None:
        self._filter = key
        self._relayout()

    def _relayout(self) -> None:
        while self._grid.count():
            self._grid.takeAt(0)

        visible = []
        for letter in curriculum.ALPHABET:
            p = self._progress.get(letter)
            status = p.status if p else STATUS_NOT_STARTED
            if self._filter == "to_learn" and status == STATUS_MASTERED:
                self._cards[letter].setVisible(False)
                continue
            if self._filter == "mastered" and status != STATUS_MASTERED:
                self._cards[letter].setVisible(False)
                continue
            visible.append(letter)

        for idx, letter in enumerate(visible):
            card = self._cards[letter]
            card.setVisible(True)
            self._grid.addWidget(card, idx // COLUMNS, idx % COLUMNS)

    def _on_card(self, letter: str) -> None:
        if curriculum.is_recognizable(letter):
            self.practice_letter.emit(letter)
