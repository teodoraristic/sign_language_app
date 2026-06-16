"""
curriculum.py

Static description of the "course content" — which letters exist, which are
recognizable (static) and which involve motion (J, Z → Level 3), the learning
order and level metadata. Purely stateless and database-free; the UI and
ProgressService read from here.
"""

from dataclasses import dataclass

import config

# All letters of the alphabet, in the order they are learned
ALPHABET = [chr(c) for c in range(ord("A"), ord("Z") + 1)]  # A..Z

# Motion letters — the model does NOT recognize them in Level 1 (they go to Level 3)
MOTION_LETTERS = {"J", "Z"}

# Static letters that the classifier recognizes (24)
STATIC_LETTERS = [c for c in ALPHABET if c not in MOTION_LETTERS]


@dataclass(frozen=True)
class Level:
    """Metadata about a single course level (for the left navigation / Home)."""
    number: int
    key: str
    title: str
    subtitle: str
    locked: bool


# Level 3 is locked and NOT implemented here — just metadata for the UI.
LEVELS = [
    Level(1, "alphabet", "Alphabet", "26 letters · A–Z", locked=False),
    Level(2, "fingerspelling", "Fingerspelling", "Words, letter by letter", locked=False),
    Level(3, "common_words", "Common Words",
          f"Unlocks at {int(config.LEVEL3_UNLOCK_RATIO * 100)}% above", locked=True),
]


def is_recognizable(letter: str) -> bool:
    """True if the letter can be practiced in Level 1 (static, the model knows it)."""
    return letter.upper() in STATIC_LETTERS


def next_letters(mastered: set[str], n: int = 3) -> list[str]:
    """
    Next letters to practice: the first ones in order that are not yet mastered
    and that are recognizable (skips J/Z).

    Args:
        mastered: the set of already mastered letters.
        n: how many letters to return (for "Next up H · I · J").
    """
    upcoming = [c for c in STATIC_LETTERS if c not in mastered]
    return upcoming[:n]
