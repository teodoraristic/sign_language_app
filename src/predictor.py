"""
predictor.py

Clean API for predicting a gesture from a video frame or image.
Uses the trained model and the landmark extractor.

Example usage:
    predictor = GesturePredictor()
    result = predictor.predict(frame_bgr)
    if result.letter:
        print(f"Detected: {result.letter} ({result.confidence:.1%})")
"""

import pickle
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import config
from landmark_extractor import LandmarkExtractor


@dataclass
class PredictionResult:
    """Result of a single prediction."""
    letter: str | None               # Predicted letter or None
    confidence: float                # Probability [0, 1]
    hand_detected: bool              # Whether a hand is visible at all
    top3: list[tuple[str, float]]    # Top 3 candidates
    landmarks: np.ndarray | None = None  # (21,2) image coords [0,1] for UI overlay


class GesturePredictor:
    """
    Encapsulates the landmark extractor + sklearn classifier.

    Thread-safety: not thread-safe because of the MediaPipe session.
    For multithreaded use, create a separate instance per thread.
    """

    DEFAULT_MODEL_PATH = config.MODEL_PATH
    DEFAULT_ENCODER_PATH = config.ENCODER_PATH

    def __init__(
        self,
        model_path: Path | str | None = None,
        encoder_path: Path | str | None = None,
        confidence_threshold: float = 0.0,
        stream_mode: bool = False,
    ):
        model_path = Path(model_path) if model_path else self.DEFAULT_MODEL_PATH
        encoder_path = Path(encoder_path) if encoder_path else self.DEFAULT_ENCODER_PATH

        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found: {model_path}\n"
                "Run: python scripts/train_classifier.py"
            )

        with open(model_path, "rb") as f:
            self._clf = pickle.load(f)
        with open(encoder_path, "rb") as f:
            self._le = pickle.load(f)

        self._extractor = LandmarkExtractor(static_image_mode=not stream_mode)
        self._threshold = confidence_threshold

    def predict(self, frame_bgr: np.ndarray) -> PredictionResult:
        features, raw = self._extractor.extract_with_raw(frame_bgr)

        if features is None:
            return PredictionResult(letter=None, confidence=0.0, hand_detected=False, top3=[])

        proba = self._clf.predict_proba(features.reshape(1, -1))[0]
        top3_idx = np.argsort(proba)[::-1][:3]
        top3 = [(self._le.classes_[i], float(proba[i])) for i in top3_idx]
        best_letter, best_conf = top3[0]

        if best_conf < self._threshold:
            return PredictionResult(letter=None, confidence=best_conf,
                                    hand_detected=True, top3=top3, landmarks=raw)

        return PredictionResult(letter=best_letter, confidence=best_conf,
                                hand_detected=True, top3=top3, landmarks=raw)

    def predict_path(self, image_path: Path | str) -> PredictionResult:
        import cv2
        img = cv2.imread(str(image_path))
        if img is None:
            raise FileNotFoundError(f"Could not load: {image_path}")
        return self.predict(img)

    def close(self):
        self._extractor.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
