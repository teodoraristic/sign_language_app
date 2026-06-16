"""
camera_view.py

Dark panel that shows the live frame and draws the hand skeleton over it,
a box around the hand and a confidence label — just like in the reference design.
"""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

from predictor import PredictionResult
from ui import theme
from ui.widgets.skeleton import HAND_CONNECTIONS, draw_skeleton


class CameraView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._image: QImage | None = None
        self._result: PredictionResult | None = None
        self._placeholder = "Camera off"
        self.setMinimumSize(420, 300)

    def set_placeholder(self, text: str) -> None:
        self._placeholder = text
        self._image = None
        self.update()

    def update_frame(self, image: QImage, result) -> None:
        self._image = image
        self._result = result
        self.update()

    # ------------------------------------------------------------------

    def _image_rect(self) -> QRectF:
        """Letterbox rect that preserves the image aspect ratio within the widget."""
        rect = QRectF(self.rect())
        if self._image is None or self._image.isNull():
            return rect
        iw, ih = self._image.width(), self._image.height()
        scale = min(rect.width() / iw, rect.height() / ih)
        dw, dh = iw * scale, ih * scale
        return QRectF(rect.left() + (rect.width() - dw) / 2,
                      rect.top() + (rect.height() - dh) / 2, dw, dh)

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.fillRect(self.rect(), QColor(theme.CAMERA_BG))

        if self._image is None or self._image.isNull():
            painter.setPen(QColor("#6B6B6B"))
            painter.drawText(self.rect(), Qt.AlignCenter, self._placeholder)
            painter.end()
            return

        rect = self._image_rect()
        painter.drawImage(rect, self._image)

        res = self._result
        if res is None or not getattr(res, "hand_detected", False):
            painter.end()
            return

        lm = getattr(res, "landmarks", None)
        if lm is None or len(lm) < 21:
            painter.end()
            return

        pts = [QPointF(rect.left() + float(x) * rect.width(),
                       rect.top() + float(y) * rect.height()) for x, y in lm]

        # Box around the hand
        xs = [p.x() for p in pts]
        ys = [p.y() for p in pts]
        pad = 26
        box = QRectF(min(xs) - pad, min(ys) - pad,
                     (max(xs) - min(xs)) + 2 * pad, (max(ys) - min(ys)) + 2 * pad)
        pen = QPen(QColor(theme.PRIMARY), 1.6)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(box, 6, 6)

        # Skeleton
        draw_skeleton(painter, pts, QColor(theme.PRIMARY), QColor("#9BE8DA"),
                      line_w=2.0, point_r=3.0)

        # Label chip "hand · 96%"
        conf = getattr(res, "confidence", 0.0)
        label = f"hand · {round(conf * 100)}%"
        painter.setFont(self.font())
        fm = painter.fontMetrics()
        tw = fm.horizontalAdvance(label)
        chip = QRectF(box.left(), max(box.top() - 26, rect.top() + 4), tw + 18, 22)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(theme.PRIMARY))
        painter.drawRoundedRect(chip, 6, 6)
        painter.setPen(QColor("white"))
        painter.drawText(chip, Qt.AlignCenter, label)
        painter.end()
