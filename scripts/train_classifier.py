"""
train_classifier.py

Loads landmarks.csv, trains a Random Forest classifier,
evaluates it on the test set and saves the model.

Output in models/:
    model.pkl          — trained RandomForestClassifier
    label_encoder.pkl  — LabelEncoder for mapping int → letter

Usage:
    python scripts/train_classifier.py
    python scripts/train_classifier.py --csv data/processed/landmarks.csv --models-dir models/
"""

import argparse
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

# Add src/ to the path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import config


def load_data(csv_path: Path):
    print(f"Loading: {csv_path}")
    df = pd.read_csv(csv_path)
    print(f"  Rows: {len(df)}, Classes: {sorted(df['label'].unique())}")

    X = df.drop(columns=["label"]).values.astype(np.float32)
    y = df["label"].values
    return X, y


def train_and_evaluate(X, y, models_dir: Path, test_size: float = config.TEST_SIZE,
                       random_state: int = config.RANDOM_STATE):
    # Encode labels into integers
    le = LabelEncoder()
    y_enc = le.fit_transform(y)

    # Train/test split — stratified so each class has the same proportion
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_enc, test_size=test_size, stratify=y_enc, random_state=random_state
    )
    print(f"\nTrain: {len(X_train)} | Test: {len(X_test)}")

    # Training
    print("\nTraining Random Forest...")
    clf = RandomForestClassifier(
        n_estimators=config.N_ESTIMATORS,
        max_depth=None,       # unlimited depth
        min_samples_leaf=1,
        n_jobs=-1,            # use all CPU cores
        random_state=random_state,
    )
    clf.fit(X_train, y_train)

    # Evaluation
    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"\nTest set accuracy: {acc:.4f} ({acc*100:.2f}%)")

    print("\nPer-class report:")
    print(classification_report(y_test, y_pred, target_names=le.classes_))

    # Confusion matrix (overview)
    cm = confusion_matrix(y_test, y_pred)
    print("Confusion matrix (rows=actual, columns=predicted):")
    cm_df = pd.DataFrame(cm, index=le.classes_, columns=le.classes_)
    print(cm_df.to_string())

    # Saving the model
    models_dir.mkdir(parents=True, exist_ok=True)

    model_path = models_dir / "model.pkl"
    le_path = models_dir / "label_encoder.pkl"

    with open(model_path, "wb") as f:
        pickle.dump(clf, f)
    with open(le_path, "wb") as f:
        pickle.dump(le, f)

    print(f"\nModel saved: {model_path}")
    print(f"Label encoder saved: {le_path}")

    return clf, le, acc


def main():
    parser = argparse.ArgumentParser(description="Train the classifier for ASL gestures")
    parser.add_argument(
        "--csv",
        type=Path,
        default=config.LANDMARKS_CSV,
        help="Path to the landmarks CSV file",
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=config.MODELS_DIR,
        help="Folder for saving the model",
    )
    parser.add_argument(
        "--test-size",
        type=float,
        default=config.TEST_SIZE,
        help="Test set proportion (default: 0.2)",
    )
    args = parser.parse_args()

    if not args.csv.exists():
        print(f"ERROR: CSV does not exist: {args.csv}")
        print("First run: python scripts/build_dataset.py")
        sys.exit(1)

    X, y = load_data(args.csv)
    train_and_evaluate(X, y, args.models_dir, test_size=args.test_size)


if __name__ == "__main__":
    main()
