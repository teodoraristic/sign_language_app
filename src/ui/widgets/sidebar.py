"""
sidebar.py

Left navigation: logo, main menu (Home / Alphabet / Practice), overview of
the course levels with progress bars and a user card at the bottom.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

import curriculum
from ui import theme
from ui.widgets.common import ProgressBar

NAV_ITEMS = [
    ("home", "Home"),
    ("alphabet", "Alphabet"),
    ("practice", "Practice"),
]


def _initials(name: str) -> str:
    parts = [p for p in name.split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


class Sidebar(QWidget):
    navigate = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(theme.SIDEBAR_W)

        self._level_bars: dict[str, ProgressBar] = {}
        self._level_pct: dict[str, QLabel] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 18, 16, 16)
        root.setSpacing(4)

        root.addLayout(self._build_logo())
        root.addSpacing(18)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        self._nav_buttons: dict[str, QPushButton] = {}
        for key, label in NAV_ITEMS:
            btn = self._nav_button(key, label)
            root.addWidget(btn)

        root.addSpacing(20)
        section = QLabel("COURSE")
        section.setObjectName("navSection")
        section.setContentsMargins(12, 0, 0, 6)
        root.addWidget(section)

        for level in curriculum.LEVELS:
            root.addWidget(self._level_row(level))
            root.addSpacing(2)

        root.addStretch(1)
        self._user_card = self._build_user_card()
        root.addWidget(self._user_card)

    # ------------------------------------------------------------------

    def _build_logo(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setContentsMargins(6, 0, 0, 0)
        row.setSpacing(10)

        mark = QLabel("S")
        mark.setObjectName("logoMark")
        mark.setFixedSize(32, 32)
        mark.setAlignment(Qt.AlignCenter)

        text = QVBoxLayout()
        text.setSpacing(0)
        title = QLabel("Signary")
        title.setObjectName("logoTitle")
        sub = QLabel("ASL practice")
        sub.setObjectName("logoSub")
        text.addWidget(title)
        text.addWidget(sub)

        row.addWidget(mark)
        row.addLayout(text)
        row.addStretch(1)
        return row

    def _nav_button(self, key: str, label: str) -> QPushButton:
        btn = QPushButton(label)
        btn.setObjectName("navItem")
        btn.setCheckable(True)
        btn.setCursor(Qt.PointingHandCursor)
        btn.clicked.connect(lambda: self.navigate.emit(key))
        self._nav_group.addButton(btn)
        self._nav_buttons[key] = btn
        return btn

    def _level_row(self, level: curriculum.Level) -> QWidget:
        row = QFrame()
        lay = QVBoxLayout(row)
        lay.setContentsMargins(12, 8, 8, 8)
        lay.setSpacing(6)

        head = QHBoxLayout()
        head.setSpacing(8)
        num = QLabel(str(level.number))
        num.setStyleSheet(f"color:{theme.TEXT_FAINT}; font-size:12px; font-weight:700;")
        title = QLabel(level.title)
        title.setStyleSheet(
            f"font-size:13px; font-weight:600; "
            f"color:{theme.TEXT_FAINT if level.locked else theme.TEXT};"
        )
        pct = QLabel("—" if level.locked else "0%")
        pct.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12px;")
        pct.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        head.addWidget(num)
        head.addWidget(title)
        head.addStretch(1)
        head.addWidget(pct)
        lay.addLayout(head)

        sub = QLabel(level.subtitle)
        sub.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11px;")
        lay.addWidget(sub)

        bar = ProgressBar(0.0, height=4)
        lay.addWidget(bar)

        self._level_bars[level.key] = bar
        self._level_pct[level.key] = pct
        return row

    def _build_user_card(self) -> QWidget:
        card = QWidget()
        card.setObjectName("userCard")
        lay = QHBoxLayout(card)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(10)

        self._avatar = QLabel("?")
        self._avatar.setObjectName("avatar")
        self._avatar.setFixedSize(32, 32)
        self._avatar.setAlignment(Qt.AlignCenter)

        col = QVBoxLayout()
        col.setSpacing(0)
        self._user_name = QLabel("—")
        self._user_name.setObjectName("userName")
        self._user_meta = QLabel("0/26 letters")
        self._user_meta.setObjectName("userMeta")
        col.addWidget(self._user_name)
        col.addWidget(self._user_meta)

        lay.addWidget(self._avatar)
        lay.addLayout(col)
        lay.addStretch(1)
        return card

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def set_active(self, key: str) -> None:
        btn = self._nav_buttons.get(key)
        if btn:
            btn.setChecked(True)

    def set_user(self, name: str, mastered: int, total: int) -> None:
        self._user_name.setText(name)
        self._user_meta.setText(f"{mastered}/{total} letters")
        self._avatar.setText(_initials(name))

    def set_level_progress(self, key: str, value: float) -> None:
        if key in self._level_bars:
            self._level_bars[key].set_value(value)
            self._level_pct[key].setText(f"{round(value * 100)}%")
