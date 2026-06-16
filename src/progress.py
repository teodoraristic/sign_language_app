"""
progress.py

Progress business logic — sits between the UI and Storage.
The UI calls only this layer; it never touches SQL directly.

Main flow (Practice screen):
    svc = ProgressService(Storage())
    user = svc.get_user("Teodora")
    sid = svc.start_session(user.id)
    ...
    outcome = svc.record_rep(user.id, "H", accuracy=0.96)
    if outcome.just_mastered: ...
    svc.end_session(sid)

Home screen:
    dash = svc.get_dashboard(user.id)

Alphabet grid:
    letters = svc.get_letters(user.id)   # all letters, with status
"""

from dataclasses import dataclass
from datetime import date, timedelta

import config
import curriculum
from storage import (
    LetterProgress,
    Session,
    Storage,
    STATUS_IN_PROGRESS,
    STATUS_MASTERED,
    STATUS_NOT_STARTED,
)


@dataclass
class RepOutcome:
    """Result of a single recorded attempt (rep)."""
    letter: str
    accuracy: float
    was_clean: bool          # whether the rep passed the cleanliness threshold
    clean_reps: int          # total clean reps for that letter
    reps_to_master: int      # how many more clean reps are needed
    status: str
    just_mastered: bool      # True only on the rep that produced mastery


@dataclass
class DashboardData:
    """Everything the Home screen displays, assembled in one place."""
    user_name: str
    current_streak: int
    longest_streak: int
    letters_mastered: int
    total_letters: int
    avg_accuracy: float                 # average of the last N sessions [0,1]
    reps_today: int
    next_letters: list[str]
    recent_activity: list              # list[ActivityEvent]
    alphabet_progress: float           # share of mastered letters [0,1]


class ProgressService:
    def __init__(self, storage: Storage):
        self._db = storage

    # ------------------------------------------------------------------
    # User
    # ------------------------------------------------------------------

    def get_user(self, name: str):
        return self._db.get_or_create_user(name)

    # ------------------------------------------------------------------
    # Recording attempts + mastery + streak
    # ------------------------------------------------------------------

    def record_rep(self, user_id: int, letter: str, accuracy: float) -> RepOutcome:
        """
        Record a single attempt at a letter. Updates progress, mastery, streak and feed.

        Args:
            letter: the letter being practiced.
            accuracy: recognition confidence [0,1].
        """
        letter = letter.upper()
        p = self._db.get_letter_progress(user_id, letter) or LetterProgress(
            letter=letter, status=STATUS_NOT_STARTED, clean_reps=0,
            total_reps=0, best_accuracy=0.0, last_practiced_at=None,
        )

        was_clean = accuracy >= config.CLEAN_REP_MIN_ACCURACY
        was_mastered = p.status == STATUS_MASTERED

        p.total_reps += 1
        if was_clean:
            p.clean_reps += 1
        p.best_accuracy = max(p.best_accuracy, accuracy)
        p.last_practiced_at = date.today().isoformat()

        if p.clean_reps >= config.MASTER_CLEAN_REPS:
            p.status = STATUS_MASTERED
        else:
            p.status = STATUS_IN_PROGRESS

        just_mastered = p.status == STATUS_MASTERED and not was_mastered

        self._db.upsert_letter_progress(user_id, p)

        event_type = STATUS_MASTERED if just_mastered else "rep"
        self._db.add_activity(user_id, letter, event_type, accuracy)

        self._bump_streak(user_id)

        reps_to_master = max(config.MASTER_CLEAN_REPS - p.clean_reps, 0)
        return RepOutcome(
            letter=letter, accuracy=accuracy, was_clean=was_clean,
            clean_reps=p.clean_reps, reps_to_master=reps_to_master,
            status=p.status, just_mastered=just_mastered,
        )

    def _bump_streak(self, user_id: int) -> None:
        """Updates the daily streak based on the last active date."""
        user = self._db.get_user_by_id(user_id)
        if user is None:
            return

        today = date.today()
        last = date.fromisoformat(user.last_active_date) if user.last_active_date else None

        if last == today:
            return  # already active today, streak unchanged
        if last == today - timedelta(days=1):
            current = user.current_streak + 1
        else:
            current = 1  # break (or first day)

        longest = max(user.longest_streak, current)
        self._db.update_streak(user_id, current, longest, today.isoformat())

    # ------------------------------------------------------------------
    # Sessions (for the average accuracy on Home)
    # ------------------------------------------------------------------

    def start_session(self, user_id: int) -> int:
        return self._db.create_session(user_id)

    def end_session(self, session_id: int, avg_accuracy: float, reps: int) -> None:
        self._db.end_session(session_id, avg_accuracy, reps)

    # ------------------------------------------------------------------
    # Reads for the UI
    # ------------------------------------------------------------------

    def get_letters(self, user_id: int) -> list[LetterProgress]:
        """
        All letters of the alphabet with status — for the Alphabet grid.
        Letters without a record get 'not_started'.
        """
        saved = self._db.get_all_letter_progress(user_id)
        result: list[LetterProgress] = []
        for letter in curriculum.ALPHABET:
            result.append(
                saved.get(letter)
                or LetterProgress(letter, STATUS_NOT_STARTED, 0, 0, 0.0, None)
            )
        return result

    def get_dashboard(self, user_id: int) -> DashboardData:
        user = self._db.get_user_by_id(user_id)
        saved = self._db.get_all_letter_progress(user_id)

        mastered = {l for l, p in saved.items() if p.status == STATUS_MASTERED}
        total = len(curriculum.STATIC_LETTERS)

        sessions = self._db.get_recent_sessions(user_id, config.SESSION_WINDOW)
        avg_accuracy = self._avg_session_accuracy(sessions)

        return DashboardData(
            user_name=user.name,
            current_streak=user.current_streak,
            longest_streak=user.longest_streak,
            letters_mastered=len(mastered),
            total_letters=total,
            avg_accuracy=avg_accuracy,
            reps_today=self._db.count_reps_on(user_id, date.today().isoformat()),
            next_letters=curriculum.next_letters(mastered),
            recent_activity=self._db.get_recent_activity(user_id, config.RECENT_ACTIVITY_LIMIT),
            alphabet_progress=len(mastered) / total if total else 0.0,
        )

    @staticmethod
    def _avg_session_accuracy(sessions: list[Session]) -> float:
        scored = [s.avg_accuracy for s in sessions if s.reps > 0]
        return sum(scored) / len(scored) if scored else 0.0
