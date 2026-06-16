"""
build_dataset.py

Iterates through the Kaggle ASL Alphabet dataset and, for each image,
extracts MediaPipe hand landmarks, then saves everything to a CSV.

Expected folder structure:
    data/raw/asl_alphabet_train/
        A/  (.jpg images)
        B/
        ...
        Y/
        del/
        nothing/
        space/

Output:
    data/processed/landmarks.csv
        Columns: label, f0, f1, ..., f41

Usage:
    python scripts/build_dataset.py
    python scripts/build_dataset.py --data-dir data/raw/asl_alphabet_train --out data/processed/landmarks.csv
    python scripts/build_dataset.py --max-per-class 1000
"""

import argparse
import csv
import sys
from pathlib import Path

# Force UTF-8 output on Windows terminals
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace") # type: ignore

# Add src/ to the path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import config
from landmark_extractor import LandmarkExtractor


def build_dataset(
    data_dir: Path,
    out_path: Path,
    skip_classes: set[str] | None = None,
    max_per_class: int | None = None,
):
    """
    Args:
        data_dir: Root folder with one subfolder per class.
        out_path: Path of the output CSV file.
        skip_classes: Set of class names to skip.
        max_per_class: Max number of images per class (None = all).
    """
    if skip_classes is None:
        skip_classes = config.SKIP_CLASSES

    out_path.parent.mkdir(parents=True, exist_ok=True)

    header = ["label"] + [f"f{i}" for i in range(LandmarkExtractor.FEATURE_SIZE)]

    total_written = 0
    total_skipped = 0

    with open(out_path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(header)

        with LandmarkExtractor(static_image_mode=True) as extractor:
            class_dirs = sorted([d for d in data_dir.iterdir() if d.is_dir()])

            for class_dir in class_dirs:
                label = class_dir.name

                if label in skip_classes:
                    print(f"  Skipping class: {label}")
                    continue

                image_files = list(class_dir.glob("*.jpg")) + list(class_dir.glob("*.png"))
                if not image_files:
                    print(f"  No images in: {class_dir}")
                    continue

                if max_per_class is not None:
                    image_files = image_files[:max_per_class]

                class_written = 0
                class_skipped = 0
                total_files = len(image_files)

                for i, img_path in enumerate(image_files):
                    try:
                        features = extractor.extract_from_path(img_path)
                    except Exception as e:
                        print(f"    Error ({img_path.name}): {e}")
                        class_skipped += 1
                        continue

                    if features is None:
                        class_skipped += 1
                        continue

                    writer.writerow([label] + features.tolist())

                    # Augmentation: mirroring (left hand)
                    # x-coordinates are at even indices (f0, f2, f4, ...)
                    # We negate them to obtain the mirrored gesture
                    mirrored = features.copy()
                    mirrored[0::2] *= -1  # negates all x-coordinates
                    writer.writerow([label] + mirrored.tolist())

                    class_written += 1

                    if (i + 1) % 500 == 0:
                        print(f"  {label}: {i + 1}/{total_files}...", flush=True)

                print(f"  {label}: {class_written} OK, {class_skipped} skipped")
                total_written += class_written
                total_skipped += class_skipped

    print(f"\nTotal: {total_written} rows saved -> {out_path}")
    print(f"Skipped (no detection): {total_skipped}")


def main():
    parser = argparse.ArgumentParser(description="Build the landmark dataset from ASL images")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=config.RAW_DATA_DIR,
        help="Root folder with one subfolder per class",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=config.LANDMARKS_CSV,
        help="Output CSV path",
    )
    parser.add_argument(
        "--max-per-class",
        type=int,
        default=None,
        metavar="N",
        help="Maximum number of images per class (default: all)",
    )
    args = parser.parse_args()

    if not args.data_dir.exists():
        print(f"ERROR: data_dir does not exist: {args.data_dir}")
        print("Download the Kaggle ASL Alphabet dataset and unzip it into data/raw/")
        sys.exit(1)

    print(f"Loading images from: {args.data_dir}")
    print(f"Output: {args.out}")
    if args.max_per_class:
        print(f"Max per class: {args.max_per_class}")
    print()
    build_dataset(args.data_dir, args.out, max_per_class=args.max_per_class)


if __name__ == "__main__":
    main()
