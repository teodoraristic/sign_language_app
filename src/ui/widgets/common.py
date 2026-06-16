"""
common.py

Small shared widgets: a thin progress bar and a subtle card shadow.
"""

from __future__ import annotations

from PySide6.QtCore import (
    Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt, Signal,
)
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QWidget

from ui import theme


def soft_shadow(widget: QWidget, blur: int = 24, y: int = 6, alpha: int = 22) -> None:
    """Adds a subtle shadow to cards (macOS sense of depth)."""
    eff = QGraphicsDropShadowEffect(widget)
    eff.setBlurRadius(blur)
    eff.setOffset(0, y)
    eff.setColor(QColor(0, 0, 0, alpha))
    widget.setGraphicsEffect(eff)


class RepDot(QWidget):
    """
    A single dot in the mastery stepper. Three states:
      done   — filled (completed rep)
      next   — next in line: clickable, with a hover animation (pulses)
      locked — still locked (empty)
    """

    clicked = Signal()
    DONE, NEXT, LOCKED = "done", "next", "locked"

    def __init__(self, diameter: int = 16, parent=None):
        super().__init__(parent)
        self._d = diameter
        self.setFixedSize(diameter + 10, diameter + 10)
        self._state = self.LOCKED
        self._hover = 0.0
        self._anim = QPropertyAnimation(self, b"hover", self)
        self._anim.setDuration(170)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def set_state(self, state: str) -> None:
        if state != self._state:
            self._state = state
            self.setCursor(Qt.PointingHandCursor if state == self.NEXT else Qt.ArrowCursor)
            if state != self.NEXT:
                self._animate(0.0)
            self.update()

    def get_hover(self) -> float:
        return self._hover

    def set_hover(self, value: float) -> None:
        self._hover = value
        self.update()

    hover = Property(float, get_hover, set_hover)

    def _animate(self, to: float) -> None:
        self._anim.stop()
        self._anim.setEndValue(to)
        self._anim.start()

    def enterEvent(self, event):  # noqa: N802
        if self._state == self.NEXT:
            self._animate(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):  # noqa: N802
        self._animate(0.0)
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if self._state == self.NEXT and event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        c = QPointF(self.width() / 2, self.height() / 2)
        base = self._d / 2

        if self._state == self.DONE:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(theme.PRIMARY))
            p.drawEllipse(c, base, base)
        elif self._state == self.NEXT:
            ring = base * (1.0 + 0.18 * self._hover)
            p.setPen(Qt.NoPen)
            halo = QColor(theme.PRIMARY)
            halo.setAlphaF(0.18 + 0.22 * self._hover)
            p.setBrush(halo)
            p.drawEllipse(c, ring + 3, ring + 3)
            p.setPen(QPen(QColor(theme.PRIMARY), 2))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(c, ring - 1, ring - 1)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(theme.PRIMARY))
            p.drawEllipse(c, base * (0.4 + 0.12 * self._hover), base * (0.4 + 0.12 * self._hover))
        else:  # LOCKED
            p.setPen(QPen(QColor(theme.BORDER_STRONG), 1))
            p.setBrush(QColor(theme.TRACK))
            p.drawEllipse(c, base - 1, base - 1)
        p.end()


class ProgressBar(QWidget):
    """Thin rounded progress bar, value in [0,1]."""

    def __init__(self, value: float = 0.0, height: int = 6,
                 color: str = theme.PRIMARY, parent=None):
        super().__init__(parent)
        self._value = max(0.0, min(1.0, value))
        self._color = color
        self.setFixedHeight(height)

    def set_value(self, value: float) -> None:
        self._value = max(0.0, min(1.0, value))
        self.update()

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(Qt.NoPen)

        r = self.height() / 2
        rect = QRectF(self.rect())
        painter.setBrush(QColor(theme.TRACK))
        painter.drawRoundedRect(rect, r, r)

        if self._value > 0:
            w = max(self.height(), rect.width() * self._value)
            fill = QRectF(rect.left(), rect.top(), w, rect.height())
            painter.setBrush(QColor(self._color))
            painter.drawRoundedRect(fill, r, r)
        painter.end()
