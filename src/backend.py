"""
backend.py

Single entry point for the PySide6 UI. Assembles all the parts (recognition,
progress, database, reference handshapes) behind one object so the UI doesn't
have to know about the internal modules.

Example (in the UI layer):
    from backend import Signary

    app = Signary(user_name="Teodora")

    # Home screen
    dash = app.dashboard()

    # Alphabet grid
    letters = app.letters()

    # Practice screen
    target = app.reference("H")            # (21,2) skeleton to draw
    sid = app.start_session()
    result = app.predict(frame_bgr)        # live, per frame
    if result.letter == "H":
        outcome = app.record_rep("H", result.confidence)
    app.end_session(sid, avg_accuracy, reps)

    app.close()

The camera stays in the UI layer; the backend receives ready-made frames.
"""

import config
from predictor import GesturePredictor, PredictionResult
from progress import DashboardData, ProgressService, RepOutcome
from reference import ReferenceHandshapes
from storage import LetterProgress, Storage


class Signary:
    """Facade over the whole backend — a single object for the UI."""

    def __init__(self, user_name: str, db_path=config.DB_PATH):
        self._storage = Storage(db_path)
        self._progress = ProgressService(self._storage)
        self._predictor = GesturePredictor(stream_mode=True)
        self._reference = ReferenceHandshapes()
        self._user = self._progress.get_user(user_name)

    # ------------------------------------------------------------------
    # Recognition (live)
    # ------------------------------------------------------------------

    def predict(self, frame_bgr) -> PredictionResult:
        """Recognize the gesture from a single camera frame (BGR numpy)."""
        return self._predictor.predict(frame_bgr)

    def reference(self, letter: str):
        """Reference 21-point skeleton for the target panel; None for J/Z."""
        return self._reference.get(letter)

    # ------------------------------------------------------------------
    # Progress
    # ------------------------------------------------------------------

    def record_rep(self, letter: str, accuracy: float) -> RepOutcome:
        return self._progress.record_rep(self._user.id, letter, accuracy)

    def dashboard(self) -> DashboardData:
        return self._progress.get_dashboard(self._user.id)

    def letters(self) -> list[LetterProgress]:
        return self._progress.get_letters(self._user.id)

    def letter_progress(self, letter: str) -> LetterProgress | None:
        """Progress for a single letter (clean reps, status) — None if absent."""
        return self._storage.get_letter_progress(self._user.id, letter.upper())

    def reset_letter(self, letter: str) -> None:
        """Deletes all reps for a letter — the user starts over (0/3)."""
        self._storage.reset_letter_progress(self._user.id, letter.upper())

    def start_session(self) -> int:
        return self._progress.start_session(self._user.id)

    def end_session(self, session_id: int, avg_accuracy: float, reps: int) -> None:
        self._progress.end_session(session_id, avg_accuracy, reps)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    @property
    def user(self):
        return self._user

    def close(self) -> None:
        self._predictor.close()
        self._storage.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
