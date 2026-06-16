"""
camera.py

The camera runs in a separate thread (QThread) so the UI stays smooth. It reads
frames via OpenCV, mirrors them horizontally (selfie view), runs them through
the backend prediction and emits a finished QImage + PredictionResult to the
Practice screen.

GesturePredictor is not thread-safe, but it is used exclusively by this thread.
"""

from __future__ import annotations

from typing import Callable

import cv2
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage


class CameraWorker(QThread):
    frame_ready = Signal(QImage, object)   # (image, PredictionResult)
    opened = Signal(int, int, float)       # width, height, fps
    failed = Signal(str)

    def __init__(self, predict_fn: Callable, camera_index: int = 0, parent=None):
        super().__init__(parent)
        self._predict = predict_fn
        self._index = camera_index
        self._running = False

    def run(self) -> None:  # noqa: D401
        cap = cv2.VideoCapture(self._index, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(self._index)
        if not cap.isOpened():
            self.failed.emit("Camera not available")
            return

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 1280
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 720
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.opened.emit(w, h, fps)

        self._running = True
        try:
            while self._running:
                ok, frame = cap.read()
                if not ok:
                    continue

                # IMPORTANT: prediction runs on the ORIGINAL frame. If predicting
                # on the mirrored frame, the model sees a mirrored hand and a group
                # of asymmetric letters (G, H, P, Q...) gets misrecognized.
                try:
                    result = self._predict(frame)
                except Exception:  # noqa: BLE001 — prediction must not crash the thread
                    result = None

                # The display is mirrored (selfie). We mirror the landmarks for
                # drawing so they line up with the displayed image, but only AFTER
                # the prediction.
                display = cv2.flip(frame, 1)
                if result is not None and getattr(result, "landmarks", None) is not None:
                    lm = result.landmarks.copy()
                    lm[:, 0] = 1.0 - lm[:, 0]
                    result.landmarks = lm

                rgb = cv2.cvtColor(display, cv2.COLOR_BGR2RGB)
                fh, fw, ch = rgb.shape
                image = QImage(rgb.data, fw, fh, ch * fw, QImage.Format_RGB888).copy()
                self.frame_ready.emit(image, result)
        finally:
            cap.release()

    def stop(self) -> None:
        self._running = False
        self.wait(1500)
