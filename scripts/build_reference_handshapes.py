"""
build_reference_handshapes.py

Computes the average ("canonical") handshape per letter from landmarks.csv and
saves it as JSON that the UI uses to draw the target skeleton on the Practice screen.

Important — augmentation:
    build_dataset.py writes TWO rows per image: the original then the mirrored one
    (x-coordinates negated). Averaging the original and the mirrored one would cancel
    out the x-axis, so only the ORIGINAL rows are used (every other row within a
    single letter's block).

Output:
    data/processed/reference_landmarks.json
        { "A": [[x,y], ... 21 points], "B": [...], ... }   (normalized)

Usage:
    python scripts/build_reference_handshapes.py
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# Add src/ to the path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import config


def build_reference(csv_path: Path, out_path: Path) -> None:
    print(f"Loading: {csv_path}")
    df = pd.read_csv(csv_path)

    feature_cols = [f"f{i}" for i in range(config.FEATURE_SIZE)]
    references: dict[str, list] = {}

    for letter in sorted(df["label"].unique()):
        group = df[df["label"] == letter]
        # Only the original rows (every other one) — skips the mirrored ones
        originals = group.iloc[0::2]
        mean = originals[feature_cols].mean().to_numpy(dtype=np.float32)
        # (42,) -> (21, 2)
        points = mean.reshape(config.NUM_LANDMARKS, 2)
        references[str(letter)] = points.tolist()
        print(f"  {letter}: {len(originals)} originals -> reference")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(references, f, indent=2)

    print(f"\nSaved {len(references)} reference handshapes -> {out_path}")


def main():
    if not config.LANDMARKS_CSV.exists():
        print(f"ERROR: CSV does not exist: {config.LANDMARKS_CSV}")
        print("First run: python scripts/build_dataset.py")
        sys.exit(1)
    build_reference(config.LANDMARKS_CSV, config.REFERENCE_LANDMARKS_PATH)


if __name__ == "__main__":
    main()
