"""
skeleton.py

Draws the 21-point MediaPipe hand skeleton. Used in three places:
  - Target panel (Practice) and Home thumbnail -> static reference skeleton
  - Alphabet grid cards                         -> small thumbnail
  - Live camera overlay                         -> drawn directly over the frame

The reference skeleton coordinates are relative to the wrist (point 0), with y
increasing downward (image coords), so a direct mapping to the widget gives the
correct orientation.
"""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ui import theme

# MediaPipe Hand connections (21 points)
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),          # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),          # index finger
    (5, 9), (9, 10), (10, 11), (11, 12),     # middle finger
    (9, 13), (13, 14), (14, 15), (15, 16),   # ring finger
    (13, 17), (17, 18), (18, 19), (19, 20),  # little finger
    (0, 17),                                  # palm base
]


def _fit_points(coords: np.ndarray, rect: QRectF, padding: float) -> list[QPointF]:
    """Scales coords (N,2) uniformly to fit into rect with a margin, centered."""
    xs, ys = coords[:, 0], coords[:, 1]
    min_x, max_x = float(xs.min()), float(xs.max())
    min_y, max_y = float(ys.min()), float(ys.max())
    span_x = max(max_x - min_x, 1e-6)
    span_y = max(max_y - min_y, 1e-6)

    avail_w = rect.width() - 2 * padding
    avail_h = rect.height() - 2 * padding
    scale = min(avail_w / span_x, avail_h / span_y)

    draw_w = span_x * scale
    draw_h = span_y * scale
    off_x = rect.left() + padding + (avail_w - draw_w) / 2
    off_y = rect.top() + padding + (avail_h - draw_h) / 2

    return [
        QPointF(off_x + (x - min_x) * scale, off_y + (y - min_y) * scale)
        for x, y in coords
    ]


def draw_skeleton(
    painter: QPainter,
    points: list[QPointF],
    line_color: QColor,
    point_color: QColor,
    line_w: float = 2.0,
    point_r: float = 3.5,
) -> None:
    """Draw bones + joints from already-mapped points."""
    painter.setRenderHint(QPainter.Antialiasing, True)

    pen = QPen(line_color, line_w)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    for a, b in HAND_CONNECTIONS:
        if a < len(points) and b < len(points):
            painter.drawLine(points[a], points[b])

    painter.setPen(Qt.NoPen)
    painter.setBrush(point_color)
    for p in points:
        painter.drawEllipse(p, point_r, point_r)


class HandSkeleton(QWidget):
    """
    Static hand skeleton. Shows the reference handshape or 'no data'.

    Variants (preset):
      'panel'      large, dark lines on light
      'thumb'      small, for grid cards
      'thumb_soft' small, teal (mastered cards)
    """

    PRESETS = {
        "panel": dict(line="#2A2A28", point="#2A2A28", line_w=2.2, point_r=4.0,
                      padding=44, dots=True),
        "thumb": dict(line="#3A3A38", point="#3A3A38", line_w=1.4, point_r=2.2,
                      padding=14, dots=False),
        "thumb_soft": dict(line=theme.PRIMARY, point=theme.PRIMARY, line_w=1.4,
                           point_r=2.2, padding=14, dots=False),
        "thumb_faint": dict(line="#C7C7C2", point="#C7C7C2", line_w=1.4,
                            point_r=2.2, padding=14, dots=False),
        "hero": dict(line=theme.PRIMARY, point=theme.PRIMARY, line_w=1.8,
                     point_r=3.0, padding=26, dots=False),
    }

    def __init__(self, preset: str = "panel", parent=None):
        super().__init__(parent)
        self._coords: np.ndarray | None = None
        self._cfg = self.PRESETS[preset]
        self._mirror = False

    def set_coords(self, coords: np.ndarray | None) -> None:
        self._coords = coords
        self.update()

    def set_mirror(self, mirror: bool) -> None:
        """Mirror the skeleton horizontally (show the opposite hand)."""
        self._mirror = mirror
        self.update()

    def is_mirrored(self) -> bool:
        return self._mirror

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        rect = QRectF(self.rect())

        cfg = self._cfg
        if cfg["dots"]:
            self._draw_dot_grid(painter, rect)

        if self._coords is None or len(self._coords) < 21:
            painter.setPen(QColor(theme.TEXT_FAINT))
            painter.drawText(rect, Qt.AlignCenter, "no reference")
            painter.end()
            return

        coords = self._coords
        if self._mirror:
            coords = coords.copy()
            coords[:, 0] = -coords[:, 0]   # mirror on x before fitting

        points = _fit_points(coords, rect, cfg["padding"])
        draw_skeleton(
            painter, points,
            QColor(cfg["line"]), QColor(cfg["point"]),
            cfg["line_w"], cfg["point_r"],
        )
        painter.end()

    @staticmethod
    def _draw_dot_grid(painter: QPainter, rect: QRectF) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#E9E9E5"))
        step = 18
        y = rect.top() + 12
        while y < rect.bottom() - 6:
            x = rect.left() + 12
            while x < rect.right() - 6:
                painter.drawEllipse(QPointF(x, y), 1.0, 1.0)
                x += step
            y += step
