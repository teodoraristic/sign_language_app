"""
letter_exercise.py  (Level 1)

Logic for the single-letter exercise: the user has to show the given letter
and hold it long enough to get a confirmation.

Difference from WordBuilder (Level 2):
    - WordBuilder builds a word from several letters one by one
    - LetterExercise has a fixed target and only asks: "is it correct?"

Example usage:
    exercise = LetterExercise(target="A")

    # In the camera loop:
    result = predictor.predict(frame)
    status = exercise.update(result)

    if status.just_completed:
        print("Well done! Next letter...")
        exercise.next_letter("B")

    draw_progress_bar(status.progress)
    draw_feedback(status.is_correct)
"""

import time
from dataclasses import dataclass

import config
from predictor import PredictionResult


@dataclass
class ExerciseStatus:
    """State of the exercise after a single frame."""
    target: str               # Target letter
    predicted: str | None     # What the model sees (None if no hand)
    is_correct: bool          # Whether the user is showing the correct letter
    confidence: float         # Prediction confidence
    progress: float           # Hold progress [0.0, 1.0]
    just_completed: bool      # True only on the frame when the exercise is completed
    completed: bool           # True from the moment of completion onward


class LetterExercise:
    """
    Tracks whether the user is correctly showing the given letter.

    A letter is "accepted" when the user holds the correct sign
    continuously for longer than hold_seconds (default 1.0s).
    """

    def __init__(
        self,
        target: str,
        hold_seconds: float = config.HOLD_SECONDS,
        min_confidence: float = config.MIN_CONFIDENCE,
    ):
        """
        Args:
            target: The letter the user has to show (e.g. "A").
            hold_seconds: How many seconds they have to hold the correct sign.
            min_confidence: Minimum prediction confidence.
        """
        self._target = target.upper()
        self._hold_seconds = hold_seconds
        self._min_confidence = min_confidence

        self._hold_start: float | None = None
        self._completed = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update(self, prediction: PredictionResult) -> ExerciseStatus:
        """
        Process a single frame of prediction.

        Args:
            prediction: PredictionResult from GesturePredictor.predict()

        Returns:
            ExerciseStatus with all the information for the UI.
        """
        predicted = prediction.letter
        confidence = prediction.confidence

        # Filter out weak confidence
        if confidence < self._min_confidence:
            predicted = None

        is_correct = (predicted == self._target)

        # Update the hold timer
        if is_correct and not self._completed:
            if self._hold_start is None:
                self._hold_start = time.monotonic()
            elapsed = time.monotonic() - self._hold_start
            progress = min(elapsed / self._hold_seconds, 1.0)
        else:
            if not self._completed:
                self._hold_start = None
            progress = 1.0 if self._completed else 0.0

        # Check for completion
        just_completed = False
        if not self._completed and progress >= 1.0:
            self._completed = True
            just_completed = True

        return ExerciseStatus(
            target=self._target,
            predicted=predicted,
            is_correct=is_correct,
            confidence=confidence,
            progress=progress,
            just_completed=just_completed,
            completed=self._completed,
        )

    def next_letter(self, new_target: str) -> None:
        """Set a new target letter and reset the state."""
        self._target = new_target.upper()
        self._hold_start = None
        self._completed = False

    def reset(self) -> None:
        """Reset only the hold timer (same letter)."""
        self._hold_start = None
        self._completed = False

    @property
    def target(self) -> str:
        return self._target

    @property
    def completed(self) -> bool:
        return self._completed

    @property
    def progress(self) -> float:
        """Progress toward completion [0.0, 1.0]. Useful if you don't use update()."""
        if self._completed:
            return 1.0
        if self._hold_start is None:
            return 0.0
        return min((time.monotonic() - self._hold_start) / self._hold_seconds, 1.0)
