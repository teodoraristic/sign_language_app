"""
home.py

Home / dashboard screen. Greeting, a "continue" card with the next letter,
three stat cards (streak, mastered, average accuracy) and a feed of recent
activity. Reads DashboardData from the backend.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from progress import DashboardData
from storage import ActivityEvent, STATUS_MASTERED
from ui import theme
from ui.widgets.common import soft_shadow
from ui.widgets.skeleton import HandSkeleton


def _greeting() -> str:
    h = datetime.now().hour
    if h < 12:
        return "Good morning"
    if h < 18:
        return "Good afternoon"
    return "Good evening"


def _time_ago(iso: str) -> str:
    try:
        ts = datetime.fromisoformat(iso)
    except ValueError:
        return ""
    delta = datetime.now() - ts
    secs = delta.total_seconds()
    if secs < 60:
        return "just now"
    if secs < 3600:
        return f"{int(secs // 60)}m ago"
    if ts.date() == date.today():
        return "today"
    if delta.days <= 1:
        return "yesterday"
    return f"{delta.days}d ago"


class Home(QWidget):
    continue_clicked = Signal(str)   # letter to continue with
    open_alphabet = Signal()

    def __init__(self, reference: Callable[[str], object], parent=None):
        super().__init__(parent)
        self._reference = reference

        self.setObjectName("page")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        content = QWidget()
        content.setObjectName("page")
        scroll.setWidget(content)
        self._root = QVBoxLayout(content)
        self._root.setContentsMargins(40, 32, 40, 32)
        self._root.setSpacing(20)

        self._root.addLayout(self._build_header())
        self._root.addWidget(self._build_continue_card())
        self._root.addLayout(self._build_stat_row())
        self._root.addLayout(self._build_activity_header())
        self._activity_box = QVBoxLayout()
        self._activity_box.setSpacing(0)
        self._root.addLayout(self._activity_box)
        self._root.addStretch(1)

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------

    def _build_header(self):
        row = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(2)
        # %-d does not work on Windows, so we add the day manually
        self._date_lbl = QLabel(datetime.now().strftime("%A, %B ") + str(date.today().day))
        self._date_lbl.setObjectName("muted")
        self._greet_lbl = QLabel("—")
        self._greet_lbl.setObjectName("h1")
        col.addWidget(self._date_lbl)
        col.addWidget(self._greet_lbl)
        row.addLayout(col)
        row.addStretch(1)

        self._streak_chip = QLabel("0 day streak")
        self._streak_chip.setObjectName("chip")
        row.addWidget(self._streak_chip, alignment=Qt.AlignTop)
        return row

    def _build_continue_card(self):
        card = QFrame()
        card.setObjectName("card")
        soft_shadow(card)
        lay = QHBoxLayout(card)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(22)

        thumb = QFrame()
        thumb.setObjectName("cardSoft")
        thumb.setFixedSize(132, 132)
        tl = QVBoxLayout(thumb)
        tl.setContentsMargins(6, 6, 6, 6)
        self._continue_skel = HandSkeleton("hero")
        tl.addWidget(self._continue_skel)
        lay.addWidget(thumb)

        mid = QVBoxLayout()
        mid.setSpacing(6)
        self._cont_eyebrow = QLabel("Level 1 · Alphabet")
        self._cont_eyebrow.setObjectName("eyebrow")
        self._cont_title = QLabel("Continue practicing")
        self._cont_title.setObjectName("h2")
        self._cont_desc = QLabel(
            "Pick up where you left off. Hold the handshape steady in frame "
            "and the recognizer will confirm when you've got it."
        )
        self._cont_desc.setObjectName("muted")
        self._cont_desc.setWordWrap(True)
        mid.addWidget(self._cont_eyebrow)
        mid.addWidget(self._cont_title)
        mid.addWidget(self._cont_desc)
        mid.addSpacing(6)

        stats = QHBoxLayout()
        stats.setSpacing(34)
        self._mini_best = self._mini_stat("Best accuracy", "—")
        self._mini_reps = self._mini_stat("Reps today", "0")
        self._mini_next = self._mini_stat("Next up", "—")
        stats.addLayout(self._mini_best)
        stats.addLayout(self._mini_reps)
        stats.addLayout(self._mini_next)
        stats.addStretch(1)
        mid.addLayout(stats)
        lay.addLayout(mid, 1)

        btn_col = QVBoxLayout()
        btn_col.addStretch(1)
        self._continue_btn = QPushButton("►  Continue")
        self._continue_btn.setObjectName("primary")
        self._continue_btn.setCursor(Qt.PointingHandCursor)
        self._continue_btn.clicked.connect(
            lambda: self.continue_clicked.emit(self._next_letter)
        )
        btn_col.addWidget(self._continue_btn)
        btn_col.addStretch(1)
        lay.addLayout(btn_col)

        self._next_letter = "A"
        return card

    def _mini_stat(self, label: str, value: str):
        col = QVBoxLayout()
        col.setSpacing(1)
        lab = QLabel(label)
        lab.setObjectName("statHint")
        val = QLabel(value)
        val.setStyleSheet("font-size:15px; font-weight:700;")
        col.addWidget(lab)
        col.addWidget(val)
        # also return the value label so we can update it later
        col.value_label = val  # type: ignore[attr-defined]
        return col

    def _build_stat_row(self):
        row = QHBoxLayout()
        row.setSpacing(16)
        self._stat_streak = self._stat_card("Current streak", "0", "days", "Longest: 0 days")
        self._stat_mastered = self._stat_card("Letters mastered", "0", "/ 26", "26 letters to go")
        self._stat_acc = self._stat_card("Avg. accuracy", "0", "%", "Across last 7 sessions")
        row.addWidget(self._stat_streak["card"])
        row.addWidget(self._stat_mastered["card"])
        row.addWidget(self._stat_acc["card"])
        return row

    def _stat_card(self, label: str, value: str, unit: str, hint: str) -> dict:
        card = QFrame()
        card.setObjectName("card")
        soft_shadow(card, blur=18, y=4, alpha=16)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)

        lab = QLabel(label)
        lab.setObjectName("statLabel")
        lay.addWidget(lab)

        val_row = QHBoxLayout()
        val_row.setSpacing(5)
        val = QLabel(value)
        val.setObjectName("statValue")
        unit_lbl = QLabel(unit)
        unit_lbl.setObjectName("statLabel")
        val_row.addWidget(val, alignment=Qt.AlignBottom)
        val_row.addWidget(unit_lbl, alignment=Qt.AlignBottom)
        val_row.addStretch(1)
        lay.addLayout(val_row)

        hint_lbl = QLabel(hint)
        hint_lbl.setObjectName("statHint")
        lay.addWidget(hint_lbl)
        return {"card": card, "value": val, "unit": unit_lbl, "hint": hint_lbl}

    def _build_activity_header(self):
        row = QHBoxLayout()
        title = QLabel("Recent activity")
        title.setObjectName("h2")
        link = QPushButton("View all letters")
        link.setObjectName("link")
        link.setCursor(Qt.PointingHandCursor)
        link.clicked.connect(self.open_alphabet.emit)
        row.addWidget(title)
        row.addStretch(1)
        row.addWidget(link)
        return row

    # ------------------------------------------------------------------
    # Data
    # ------------------------------------------------------------------

    def set_data(self, d: DashboardData) -> None:
        self._greet_lbl.setText(f"{_greeting()}, {d.user_name.split()[0]}")
        self._streak_chip.setText(f"{d.current_streak} day streak")

        nxt = d.next_letters[0] if d.next_letters else "A"
        self._next_letter = nxt
        self._cont_title.setText(f"Continue with the letter {nxt}")
        self._continue_skel.set_coords(self._reference(nxt))

        self._mini_best.value_label.setText(f"{round(d.avg_accuracy * 100)}%")
        self._mini_reps.value_label.setText(str(d.reps_today))
        self._mini_next.value_label.setText(" · ".join(d.next_letters) or "—")

        self._stat_streak["value"].setText(str(d.current_streak))
        self._stat_streak["hint"].setText(f"Longest: {d.longest_streak} days")

        self._stat_mastered["value"].setText(str(d.letters_mastered))
        self._stat_mastered["unit"].setText(f"/ {d.total_letters}")
        togo = max(d.total_letters - d.letters_mastered, 0)
        self._stat_mastered["hint"].setText(f"{togo} letters to go")

        self._stat_acc["value"].setText(str(round(d.avg_accuracy * 100)))

        self._populate_activity(d.recent_activity)

    def _populate_activity(self, events: list[ActivityEvent]) -> None:
        while self._activity_box.count():
            item = self._activity_box.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not events:
            empty = QLabel("No activity yet — start practicing to see progress here.")
            empty.setObjectName("muted")
            empty.setContentsMargins(2, 8, 0, 0)
            self._activity_box.addWidget(empty)
            return

        for ev in events:
            self._activity_box.addWidget(self._activity_row(ev))

    def _activity_row(self, ev: ActivityEvent) -> QWidget:
        card = QFrame()
        card.setObjectName("card")
        lay = QHBoxLayout(card)
        lay.setContentsMargins(14, 12, 16, 12)
        lay.setSpacing(12)

        mastered = ev.event_type == STATUS_MASTERED
        badge = QLabel("✓" if mastered else "◷")
        badge.setFixedSize(28, 28)
        badge.setAlignment(Qt.AlignCenter)
        bg = theme.PRIMARY_SOFT if mastered else theme.SURFACE_ALT
        fg = theme.PRIMARY if mastered else theme.TEXT_MUTED
        badge.setStyleSheet(
            f"background:{bg}; color:{fg}; border-radius:8px; font-size:14px;"
        )
        lay.addWidget(badge)

        col = QVBoxLayout()
        col.setSpacing(1)
        title = QLabel(f"Letter {ev.letter}")
        title.setStyleSheet("font-size:13px; font-weight:600;")
        if mastered:
            desc = f"Mastered · {round(ev.accuracy * 100)}% accuracy"
        else:
            desc = f"Practiced · {round(ev.accuracy * 100)}% accuracy"
        sub = QLabel(desc)
        sub.setObjectName("statHint")
        col.addWidget(title)
        col.addWidget(sub)
        lay.addLayout(col)
        lay.addStretch(1)

        when = QLabel(_time_ago(ev.created_at))
        when.setObjectName("statHint")
        lay.addWidget(when)

        wrap = QWidget()
        wl = QVBoxLayout(wrap)
        wl.setContentsMargins(0, 0, 0, 8)
        wl.addWidget(card)
        return wrap
