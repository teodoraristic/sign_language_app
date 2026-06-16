"""
word_builder.py  (Level 2 — Fingerspelling)

Three letter-confirmation modes:

  MODE_TIME   — hold the same sign for N seconds (default 0.8s)
  MODE_FRAMES — same sign for N consecutive frames (default 10)
  MODE_INSTANT — confirm immediately on the first good frame + cooldown

Example:
    builder = WordBuilder(mode=WordBuilder.MODE_TIME, confirm_after=0.5)
    builder = WordBuilder(mode=WordBuilder.MODE_FRAMES, confirm_frames=10)
    builder = WordBuilder(mode=WordBuilder.MODE_INSTANT, cooldown_after=0.8)
"""

import time
from typing import Callable

import config


class WordBuilder:

    MODE_TIME    = "time"     # Hold for N seconds
    MODE_FRAMES  = "frames"   # N consecutive frames
    MODE_INSTANT = "instant"  # Immediately + cooldown

    def __init__(
        self,
        mode: str = MODE_TIME,
        confirm_after: float = config.CONFIRM_AFTER,    # for MODE_TIME
        confirm_frames: int = config.CONFIRM_FRAMES,    # for MODE_FRAMES
        cooldown_after: float = config.COOLDOWN_AFTER,
        min_confidence: float = config.MIN_CONFIDENCE,
        on_letter_confirmed: Callable[[str], None] | None = None,
        on_word_changed: Callable[[str], None] | None = None,
    ):
        self._mode = mode
        self._confirm_after = confirm_after
        self._confirm_frames = confirm_frames
        self._cooldown_after = cooldown_after
        self._min_confidence = min_confidence
        self._on_letter = on_letter_confirmed
        self._on_word = on_word_changed

        # Candidate state
        self._current_candidate: str | None = None
        self._candidate_start: float = 0.0    # for TIME and INSTANT
        self._candidate_frame_count: int = 0  # for FRAMES

        # Cooldown
        self._blocked_until: float = 0.0
        self._last_confirmed_letter: str | None = None

        # Output
        self._letters: list[str] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update(self, letter: str | None, confidence: float = 1.0) -> bool:
        """
        Call once per frame.
        Returns True on the frame when a letter has just been confirmed.
        """
        now = time.monotonic()

        if letter is not None and confidence < self._min_confidence:
            letter = None

        # The letter changed — reset all counters
        if letter != self._current_candidate:
            self._current_candidate = letter
            self._candidate_start = now
            self._candidate_frame_count = 1 if letter else 0
            return False

        if letter is None:
            return False

        # In cooldown — reset the start so it doesn't fire as soon as it passes
        if letter == self._last_confirmed_letter and now < self._blocked_until:
            self._candidate_start = now
            self._candidate_frame_count = 0
            return False

        # Check confirmation according to the mode
        if self._mode == self.MODE_TIME:
            self._candidate_frame_count += 1
            elapsed = now - self._candidate_start
            if elapsed >= self._confirm_after:
                self._confirm(letter, now)
                return True

        elif self._mode == self.MODE_FRAMES:
            self._candidate_frame_count += 1
            if self._candidate_frame_count >= self._confirm_frames:
                self._confirm(letter, now)
                return True

        elif self._mode == self.MODE_INSTANT:
            # Confirm immediately on the first frame that is not in cooldown
            self._confirm(letter, now)
            return True

        return False

    def add_space(self) -> None:
        self._letters.append(" ")
        self._notify_word()

    def backspace(self) -> None:
        if self._letters:
            self._letters.pop()
            self._notify_word()

    def reset(self) -> None:
        self._letters.clear()
        self._current_candidate = None
        self._candidate_start = 0.0
        self._candidate_frame_count = 0
        self._blocked_until = 0.0
        self._last_confirmed_letter = None
        self._notify_word()

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def current_word(self) -> str:
        return "".join(self._letters)

    @property
    def letters(self) -> list[str]:
        return list(self._letters)

    @property
    def candidate(self) -> str | None:
        return self._current_candidate

    @property
    def progress(self) -> float:
        """Progress toward confirmation [0.0, 1.0] — for the progress bar in the UI."""
        if self._current_candidate is None:
            return 0.0

        now = time.monotonic()
        if self._current_candidate == self._last_confirmed_letter and now < self._blocked_until:
            return 0.0

        if self._mode == self.MODE_TIME:
            return min((now - self._candidate_start) / max(self._confirm_after, 0.001), 1.0)

        elif self._mode == self.MODE_FRAMES:
            return min(self._candidate_frame_count / self._confirm_frames, 1.0)

        else:  # INSTANT
            return 1.0

    @property
    def mode(self) -> str:
        return self._mode

    # ------------------------------------------------------------------
    # Private methods
    # ------------------------------------------------------------------

    def _confirm(self, letter: str, now: float) -> None:
        self._letters.append(letter)
        self._last_confirmed_letter = letter
        self._blocked_until = now + self._cooldown_after
        self._current_candidate = None
        self._candidate_start = now
        self._candidate_frame_count = 0

        if self._on_letter is not None:
            self._on_letter(letter)
        self._notify_word()

    def _notify_word(self) -> None:
        if self._on_word is not None:
            self._on_word(self.current_word)
