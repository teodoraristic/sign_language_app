"""
landmark_extractor.py

Takes an image (path or numpy BGR frame) and returns the normalized
hand landmark coordinates as a 1D numpy array of 42 values
(21 points × 2 coordinates: x, y).

Normalization:
  - coordinates are made relative to the wrist (landmark 0)
  - they are scaled by the maximum absolute value
  → robust to the position and size of the hand in the frame
"""

import urllib.request
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from pathlib import Path

import config


def _ensure_model() -> str:
    model_path = config.HAND_LANDMARKER_PATH
    if not model_path.exists():
        model_path.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading MediaPipe model from: {config._MODEL_URL}")
        urllib.request.urlretrieve(config._MODEL_URL, model_path)
        print(f"Model saved: {model_path}")
    return str(model_path)


class LandmarkExtractor:
    """Extracts and normalizes the 21 MediaPipe Hand landmarks."""

    NUM_LANDMARKS = config.NUM_LANDMARKS
    FEATURE_SIZE = config.FEATURE_SIZE  # 42

    def __init__(self, static_image_mode: bool = True,
                 min_detection_confidence: float = config.MIN_DETECTION_CONFIDENCE):
        """
        Args:
            static_image_mode: Kept for compatibility (always uses IMAGE mode).
            min_detection_confidence: Hand detection threshold.
        """
        model_path = _ensure_model()
        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=1,
            min_hand_detection_confidence=min_detection_confidence,
            running_mode=vision.RunningMode.IMAGE,
        )
        self._detector = vision.HandLandmarker.create_from_options(options)

    def extract_from_path(self, image_path: str | Path) -> np.ndarray | None:
        """
        Loads an image from disk and extracts landmarks.

        Returns:
            numpy array of shape (42,) or None if no hand is detected.
        """
        img = cv2.imread(str(image_path))
        if img is None:
            raise FileNotFoundError(f"Could not load image: {image_path}")
        return self.extract_from_frame(img)

    def extract_from_frame(self, frame_bgr: np.ndarray) -> np.ndarray | None:
        """
        Extracts landmarks from a numpy BGR frame (OpenCV format).

        Returns:
            numpy array of shape (42,) or None if no hand is detected.
        """
        features, _ = self.extract_with_raw(frame_bgr)
        return features

    def extract_with_raw(
        self, frame_bgr: np.ndarray
    ) -> tuple[np.ndarray | None, np.ndarray | None]:
        """
        Like extract_from_frame, but also returns the raw (unscaled) coordinates.

        Returns:
            (features, raw_xy) where:
              features  numpy (42,) for the classifier (or None),
              raw_xy    numpy (21, 2) in [0,1] image coordinates for drawing
                        the skeleton over the live camera (or None).
        """
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._detector.detect(mp_image)

        if not result.hand_landmarks:
            return None, None

        landmarks = result.hand_landmarks[0]
        raw_xy = np.array([[lm.x, lm.y] for lm in landmarks], dtype=np.float32)
        return self._normalize(landmarks), raw_xy

    def _normalize(self, landmarks) -> np.ndarray:
        """
        Coordinate normalization:
          1. Extract the x, y coordinates of all 21 points
          2. Subtract the wrist coordinates (point 0) → relative coordinates
          3. Divide by max(abs) → scaling into [-1, 1]
        """
        coords = np.array([[lm.x, lm.y] for lm in landmarks], dtype=np.float32)  # (21, 2)

        # Relative to the wrist
        coords -= coords[0]

        # Scaling
        max_val = np.max(np.abs(coords))
        if max_val > 0:
            coords /= max_val

        return coords.flatten()  # (42,)

    def close(self):
        self._detector.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python landmark_extractor.py <path_to_image>")
        sys.exit(1)

    with LandmarkExtractor() as extractor:
        features = extractor.extract_from_path(sys.argv[1])
        if features is None:
            print("No hand detected.")
        else:
            print(f"Extracted {len(features)} features")
            print(features)
