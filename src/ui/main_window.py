"""
main_window.py

Main window: sidebar + screen stack (Home / Alphabet / Practice). Holds a single
Signary backend instance, passes data to the screens and manages the lifecycle
of the camera and the practice session.
"""

from __future__ import annotations

import curriculum
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QStackedWidget, QWidget

from backend import Signary
from ui import theme
from ui.pages.alphabet import Alphabet
from ui.pages.home import Home
from ui.pages.practice import Practice
from ui.widgets.sidebar import Sidebar


class MainWindow(QWidget):
    def __init__(self, backend: Signary):
        super().__init__()
        self._backend = backend
        self.setObjectName("root")
        self.setWindowTitle("Signary — ASL practice")
        self.resize(1240, 760)
        self.setMinimumSize(1080, 680)

        self._session_id: int | None = None
        self._session_reps = 0
        self._session_acc = 0.0

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._sidebar = Sidebar()
        self._sidebar.navigate.connect(self._navigate)
        layout.addWidget(self._sidebar)

        self._stack = QStackedWidget()
        layout.addWidget(self._stack, 1)

        self._home = Home(self._safe_reference)
        self._alphabet = Alphabet(self._safe_reference)
        self._practice = Practice(
            self._safe_reference, self._backend.predict, self._record_rep,
            self._backend.letter_progress, self._backend.reset_letter,
        )

        self._stack.addWidget(self._home)       # 0
        self._stack.addWidget(self._alphabet)   # 1
        self._stack.addWidget(self._practice)   # 2
        self._page_index = {"home": 0, "alphabet": 1, "practice": 2}

        self._home.continue_clicked.connect(self._start_practice)
        self._home.open_alphabet.connect(lambda: self._navigate("alphabet"))
        self._alphabet.practice_letter.connect(self._start_practice)
        self._practice.back_clicked.connect(lambda: self._navigate("alphabet"))
        self._practice.progress_changed.connect(self._refresh)

        self._refresh()
        self._navigate("home")

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    def _navigate(self, key: str) -> None:
        if key == "practice":
            self._start_practice(self._next_letter())
            return
        self._leave_practice_if_needed(key)
        self._stack.setCurrentIndex(self._page_index[key])
        self._sidebar.set_active(key)

    def _start_practice(self, letter: str) -> None:
        self._practice.set_target(letter)
        self._stack.setCurrentIndex(self._page_index["practice"])
        self._sidebar.set_active("practice")
        if self._session_id is None:
            self._session_id = self._backend.start_session()
            self._session_reps = 0
            self._session_acc = 0.0
        self._practice.on_enter()

    def _leave_practice_if_needed(self, target_key: str) -> None:
        if self._stack.currentIndex() != self._page_index["practice"]:
            return
        self._practice.on_leave()
        self._end_session()

    def _end_session(self) -> None:
        if self._session_id is None:
            return
        avg = self._session_acc / self._session_reps if self._session_reps else 0.0
        self._backend.end_session(self._session_id, avg, self._session_reps)
        self._session_id = None
        self._refresh()

    # ------------------------------------------------------------------
    # Backend bridges
    # ------------------------------------------------------------------

    def _record_rep(self, letter: str, accuracy: float):
        outcome = self._backend.record_rep(letter, accuracy)
        self._session_reps += 1
        self._session_acc += accuracy
        return outcome

    def _safe_reference(self, letter: str):
        try:
            return self._backend.reference(letter)
        except Exception:  # noqa: BLE001 — e.g. missing JSON
            return None

    def _next_letter(self) -> str:
        dash = self._backend.dashboard()
        return dash.next_letters[0] if dash.next_letters else curriculum.STATIC_LETTERS[0]

    # ------------------------------------------------------------------
    # Refreshing data
    # ------------------------------------------------------------------

    def _refresh(self) -> None:
        dash = self._backend.dashboard()
        letters = self._backend.letters()

        self._home.set_data(dash)
        self._alphabet.set_letters(letters)
        self._sidebar.set_user(dash.user_name, dash.letters_mastered, len(curriculum.ALPHABET))
        self._sidebar.set_level_progress("alphabet", dash.alphabet_progress)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def closeEvent(self, event):  # noqa: N802
        self._practice.on_leave()
        self._end_session()
        self._backend.close()
        super().closeEvent(event)
