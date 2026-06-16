"""
practice.py

Practice screen — the heart of the application. On the left the reference
"target" handshape, on the right the live camera with recognition. By holding
the correct sign above the confidence threshold for HOLD_SECONDS, the rep is
confirmed and recorded in the backend (record_rep).
"""

from __future__ import annotations

import time
from typing import Callable

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QImage
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

import config
import curriculum
from ui import theme
from ui.camera import CameraWorker
from ui.widgets.camera_view import CameraView
from ui.widgets.common import ProgressBar, RepDot, soft_shadow
from ui.widgets.skeleton import HandSkeleton

STEP_DOTS = 8


class Practice(QWidget):
    back_clicked = Signal()
    progress_changed = Signal()   # rep recorded -> refresh the other screens

    def __init__(
        self,
        reference: Callable[[str], object],
        predict_fn: Callable,
        record_rep: Callable,
        progress_of: Callable | None = None,
        reset_letter: Callable | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("page")
        self._reference = reference
        self._predict = predict_fn
        self._record_rep = record_rep
        self._progress_of = progress_of
        self._reset_letter = reset_letter

        self._queue = curriculum.STATIC_LETTERS
        self._target = self._queue[0]
        self._held = 0.0               # accumulated hold time (s)
        self._last_t: float | None = None
        self._best_conf = 0.0
        self._confirmed = False        # True while waiting for the user to move to the next rep
        self._worker: CameraWorker | None = None
        self._cam_label = "1280 × 720 · 30fps"

        root = QVBoxLayout(self)
        root.setContentsMargins(40, 28, 40, 28)
        root.setSpacing(22)

        root.addLayout(self._build_topbar())

        panels = QHBoxLayout()
        panels.setSpacing(20)
        panels.addWidget(self._build_target_panel(), 1)
        panels.addWidget(self._build_camera_panel(), 1)
        root.addLayout(panels, 1)

        root.addLayout(self._build_controls())

        self._overlay = self._build_overlay()
        self._overlay.hide()

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------

    def _build_overlay(self) -> QWidget:
        backdrop = QWidget(self)
        backdrop.setObjectName("ovBackdrop")
        backdrop.setAttribute(Qt.WA_StyledBackground, True) # type: ignore
        backdrop.setStyleSheet(
            "QWidget#ovBackdrop { background: rgba(18, 20, 19, 0.55); }"
        )

        card = QFrame(backdrop)
        card.setObjectName("ovCard")
        card.setFixedWidth(380)
        card.setAttribute(Qt.WA_StyledBackground, True) # type: ignore
        # Name selector — so the border/background does NOT bleed onto children (labels/buttons).
        card.setStyleSheet(
            f"QFrame#ovCard {{ background:{theme.SURFACE}; border:1px solid {theme.BORDER};"
            f" border-radius:{theme.RADIUS}px; }}"
        )
        soft_shadow(card, blur=40, y=12, alpha=70)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(28, 26, 28, 24)
        cl.setSpacing(14)
        cl.setAlignment(Qt.AlignHCenter) # type: ignore

        check = QLabel("✓")
        check.setFixedSize(56, 56)
        check.setAlignment(Qt.AlignCenter) # type: ignore
        check.setStyleSheet(
            f"background:{theme.PRIMARY_SOFT}; color:{theme.PRIMARY};"
            f" border-radius:28px; font-size:26px; font-weight:700;"
        )
        cl.addWidget(check, alignment=Qt.AlignHCenter) # type: ignore

        self._ov_title = QLabel("Letter mastered")
        self._ov_title.setObjectName("h2")
        self._ov_title.setAlignment(Qt.AlignCenter) # type: ignore
        cl.addWidget(self._ov_title)
        cl.addSpacing(4)

        btn_row = QHBoxLayout()
        again = QPushButton("Practice again")
        again.setObjectName("ghost")
        again.setCursor(Qt.PointingHandCursor) # type: ignore
        again.clicked.connect(self._overlay_again)
        nxt = QPushButton("Next letter  →")
        nxt.setObjectName("primary")
        nxt.setCursor(Qt.PointingHandCursor) # type: ignore
        nxt.clicked.connect(self._overlay_next)
        btn_row.addWidget(again)
        btn_row.addSpacing(8)
        btn_row.addWidget(nxt)
        cl.addLayout(btn_row)

        self._overlay_card = card
        return backdrop

    def _overlay_again(self) -> None:
        self._overlay.hide()
        self._reset_attempt()

    def _overlay_next(self) -> None:
        self._overlay.hide()
        self._next_letter()

    def resizeEvent(self, event):  # noqa: N802
        if hasattr(self, "_overlay"):
            self._overlay.setGeometry(self.rect())
            self._center_overlay_card()
        super().resizeEvent(event)

    def _center_overlay_card(self) -> None:
        card = self._overlay_card
        card.adjustSize()
        x = (self._overlay.width() - card.width()) // 2
        y = (self._overlay.height() - card.height()) // 2
        card.move(max(x, 0), max(y, 0))

    def _build_topbar(self):
        row = QHBoxLayout()
        back = QPushButton("‹  Alphabet")
        back.setObjectName("ghost")
        back.setCursor(Qt.PointingHandCursor) # type: ignore
        back.clicked.connect(self.back_clicked.emit)
        row.addWidget(back, alignment=Qt.AlignLeft) # type: ignore
        row.addStretch(1)

        center = QVBoxLayout()
        center.setSpacing(0)
        eyebrow = QLabel("NOW PRACTICING")
        eyebrow.setObjectName("eyebrow")
        eyebrow.setAlignment(Qt.AlignCenter) # type: ignore
        self._big_letter = QLabel(self._target)
        self._big_letter.setAlignment(Qt.AlignCenter) # type: ignore
        self._big_letter.setStyleSheet("font-size:30px; font-weight:700;")
        center.addWidget(eyebrow)
        center.addWidget(self._big_letter)
        row.addLayout(center)

        row.addStretch(1)
        self._dots = QHBoxLayout()
        self._dots.setSpacing(6)
        dot_wrap = QWidget()
        dot_wrap.setLayout(self._dots)
        row.addWidget(dot_wrap, alignment=Qt.AlignRight) # type: ignore
        return row

    def _build_target_panel(self):
        card = QFrame()
        card.setObjectName("card")
        soft_shadow(card)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(22, 18, 22, 20)
        lay.setSpacing(14)

        header = QLabel("⊞  TARGET HANDSHAPE")
        header.setObjectName("eyebrow")
        lay.addWidget(header)

        stage = QFrame()
        stage.setObjectName("targetStage")
        stage.setStyleSheet(
            f"QFrame#targetStage {{ background:{theme.SURFACE_ALT};"
            f" border:1px solid {theme.BORDER}; border-radius:{theme.RADIUS_SM}px; }}"
        )
        sl = QVBoxLayout(stage)
        sl.setContentsMargins(8, 8, 8, 8)
        self._target_skel = HandSkeleton("panel")
        sl.addWidget(self._target_skel)
        lay.addWidget(stage, 1)

        foot = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(2)
        self._target_title = QLabel(f"Letter {self._target}")
        self._target_title.setStyleSheet("font-size:15px; font-weight:700;")
        sub = QLabel("21-point hand landmark reference")
        sub.setObjectName("statHint")
        col.addWidget(self._target_title)
        col.addWidget(sub)
        foot.addLayout(col)
        foot.addStretch(1)
        self._hand_btn = QPushButton("Right hand")
        self._hand_btn.setObjectName("chipBtn")
        self._hand_btn.setCheckable(True)
        self._hand_btn.setCursor(Qt.PointingHandCursor) # type: ignore
        self._hand_btn.setToolTip("Flip the reference to the other hand")
        self._hand_btn.clicked.connect(self._toggle_hand)
        foot.addWidget(self._hand_btn)
        lay.addLayout(foot)

        lay.addWidget(self._build_mastery_row())
        return card

    def _build_mastery_row(self) -> QWidget:
        wrap = QFrame()
        wrap.setObjectName("masteryRow")
        wrap.setStyleSheet(
            f"QFrame#masteryRow {{ background:{theme.SURFACE_ALT};"
            f" border:1px solid {theme.BORDER}; border-radius:{theme.RADIUS_SM}px; }}"
        )
        row = QHBoxLayout(wrap)
        row.setContentsMargins(14, 10, 14, 10)
        row.setSpacing(10)

        cap = QLabel("Clean reps to master")
        cap.setObjectName("statHint")
        row.addWidget(cap)
        row.addStretch(1)

        self._clean = 0
        self._rep_dots: list[RepDot] = []
        for i in range(config.MASTER_CLEAN_REPS):
            dot = RepDot()
            dot.setToolTip("Go to this rep")
            dot.clicked.connect(lambda idx=i: self._on_dot_clicked(idx))
            self._rep_dots.append(dot)
            row.addWidget(dot)

        self._rep_count = QLabel(f"0 of {config.MASTER_CLEAN_REPS}")
        self._rep_count.setStyleSheet("font-size:13px; font-weight:700;")
        row.addWidget(self._rep_count)

        self._reset_btn = QPushButton("↻")
        self._reset_btn.setObjectName("repArrow")
        self._reset_btn.setFixedSize(22, 22)
        self._reset_btn.setCursor(Qt.PointingHandCursor) # type: ignore
        self._reset_btn.setToolTip("Reset reps — start over from 0")
        self._reset_btn.clicked.connect(self._reset_reps)
        row.addWidget(self._reset_btn)
        return wrap

    def _reset_reps(self) -> None:
        """Deletes all reps for the current letter and starts over from 0 (0/3)."""
        if self._reset_letter is not None:
            try:
                self._reset_letter(self._target)
            except Exception:  # noqa: BLE001
                pass
        self._overlay.hide()
        self._set_rep_dots(0)
        self._reset_attempt()
        self.progress_changed.emit()

    def _set_rep_dots(self, clean_reps: int) -> None:
        n = config.MASTER_CLEAN_REPS
        done = max(0, min(clean_reps, n))
        self._clean = done
        for i, dot in enumerate(self._rep_dots):
            if i < done:
                dot.set_state(RepDot.DONE)
            elif i == done:                      # first empty = next in line
                dot.set_state(RepDot.NEXT)
            else:
                dot.set_state(RepDot.LOCKED)
        self._rep_count.setText(f"{done} of {n}")

    def _on_dot_clicked(self, index: int) -> None:
        """Clicking the 'next' dot moves to that rep (resets detection)."""
        if index == self._clean:
            self._go_next_rep()

    def _build_camera_panel(self):
        card = QFrame()
        card.setObjectName("cameraCard")
        card.setStyleSheet(
            f"QFrame#cameraCard {{ background:{theme.CAMERA_BG};"
            f" border-radius:{theme.RADIUS}px; }}"
        )
        soft_shadow(card)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        header = QWidget()
        hl = QHBoxLayout(header)
        hl.setContentsMargins(16, 12, 16, 12)
        self._cam_status = QLabel("●  Live camera · starting")
        self._cam_status.setStyleSheet("color:#E6E6E6; font-size:12px; font-weight:600;")
        self._cam_res = QLabel(self._cam_label)
        self._cam_res.setStyleSheet("color:#7C7C7C; font-size:12px;")
        hl.addWidget(self._cam_status)
        hl.addStretch(1)
        hl.addWidget(self._cam_res)
        lay.addWidget(header)

        self._camera = CameraView()
        lay.addWidget(self._camera, 1)

        footer = QWidget()
        fl = QVBoxLayout(footer)
        fl.setContentsMargins(16, 12, 16, 16)
        fl.setSpacing(8)

        conf_row = QHBoxLayout()
        conf_lbl = QLabel("Recognition confidence")
        conf_lbl.setStyleSheet("color:#BDBDBD; font-size:12px;")
        self._conf_pct = QLabel("0%")
        self._conf_pct.setStyleSheet("color:white; font-size:13px; font-weight:700;")
        conf_row.addWidget(conf_lbl)
        conf_row.addStretch(1)
        conf_row.addWidget(self._conf_pct)
        fl.addLayout(conf_row)

        self._conf_bar = ProgressBar(0.0, height=6)
        fl.addWidget(self._conf_bar)

        status_row = QHBoxLayout()
        status_row.setSpacing(10)
        self._status_line = QLabel("○  Show your hand in frame")
        self._status_line.setStyleSheet("color:#9A9A9A; font-size:12px; font-weight:600;")
        status_row.addWidget(self._status_line)
        status_row.addStretch(1)

        self._next_rep_btn = QPushButton("Next rep  →")
        self._next_rep_btn.setObjectName("nextRep")
        self._next_rep_btn.setCursor(Qt.PointingHandCursor) # type: ignore
        self._next_rep_btn.clicked.connect(self._go_next_rep)
        self._next_rep_btn.hide()
        status_row.addWidget(self._next_rep_btn)
        fl.addLayout(status_row)
        lay.addWidget(footer)
        return card

    def _go_next_rep(self) -> None:
        """Move to the next rep of the same letter: restart detection from scratch."""
        self._next_rep_btn.hide()
        self._overlay.hide()
        self._reset_attempt()

    def _build_controls(self):
        row = QHBoxLayout()
        row.addStretch(1)
        self._try_btn = QPushButton("↻  Try again")
        self._try_btn.setObjectName("ghost")
        self._try_btn.setCursor(Qt.PointingHandCursor) # type: ignore
        self._try_btn.clicked.connect(self._reset_attempt)
        self._next_btn = QPushButton("Next letter  →")
        self._next_btn.setObjectName("primary")
        self._next_btn.setCursor(Qt.PointingHandCursor) # type: ignore
        self._next_btn.clicked.connect(self._next_letter)
        row.addWidget(self._try_btn)
        row.addSpacing(10)
        row.addWidget(self._next_btn)
        row.addStretch(1)
        return row

    # ------------------------------------------------------------------
    # Target / dots
    # ------------------------------------------------------------------

    def set_target(self, letter: str) -> None:
        letter = letter.upper()
        if letter not in self._queue:
            letter = self._queue[0]
        self._target = letter
        self._big_letter.setText(letter)
        self._target_title.setText(f"Letter {letter}")
        self._target_skel.set_coords(self._reference(letter)) # type: ignore
        self._overlay.hide()
        self._reset_attempt()
        self._render_dots()
        self._load_rep_progress(letter)

    def _load_rep_progress(self, letter: str) -> None:
        clean = 0
        if self._progress_of is not None:
            try:
                p = self._progress_of(letter)
                clean = p.clean_reps if p else 0
            except Exception:  # noqa: BLE001
                clean = 0
        self._set_rep_dots(clean)

    def _render_dots(self) -> None:
        while self._dots.count():
            item = self._dots.takeAt(0)
            if item.widget(): # type: ignore
                item.widget().deleteLater() # type: ignore

        idx = self._queue.index(self._target)
        start = max(0, min(idx - STEP_DOTS // 2, len(self._queue) - STEP_DOTS))
        for i in range(start, min(start + STEP_DOTS, len(self._queue))):
            dot = QLabel()
            active = i == idx
            done = i < idx
            size = 8 if not active else 9
            color = theme.PRIMARY if (active or done) else theme.BORDER_STRONG
            dot.setFixedSize(size, size)
            dot.setStyleSheet(f"background:{color}; border-radius:{size // 2}px;")
            self._dots.addWidget(dot)

    # ------------------------------------------------------------------
    # Camera lifecycle
    # ------------------------------------------------------------------

    def on_enter(self) -> None:
        if self._worker is not None:
            return
        self._worker = CameraWorker(self._predict)
        self._worker.frame_ready.connect(self._on_frame)
        self._worker.opened.connect(self._on_opened)
        self._worker.failed.connect(self._on_failed)
        self._camera.set_placeholder("Starting camera…")
        self._worker.start()

    def on_leave(self) -> None:
        if self._worker is not None:
            self._worker.stop()
            self._worker = None
        self._camera.set_placeholder("Camera off")

    def _on_opened(self, w: int, h: int, fps: float) -> None:
        self._cam_label = f"{w} × {h} · {round(fps)}fps"
        self._cam_res.setText(self._cam_label)
        self._cam_status.setText("●  Live camera · detecting")
        self._cam_status.setStyleSheet(
            f"color:{theme.PRIMARY}; font-size:12px; font-weight:600;"
        )

    def _on_failed(self, msg: str) -> None:
        self._camera.set_placeholder(f"{msg}\nConnect a webcam and reopen Practice.")
        self._cam_status.setText("●  Camera not available")
        self._cam_status.setStyleSheet("color:#D9534F; font-size:12px; font-weight:600;")

    # ------------------------------------------------------------------
    # Detection / hold-to-confirm
    # ------------------------------------------------------------------

    def _on_frame(self, image: QImage, result) -> None:
        self._camera.update_frame(image, result)

        # Letter mastered -> overlay is up, do nothing until the user clicks.
        if self._overlay.isVisible():
            return

        conf = getattr(result, "confidence", 0.0) if result else 0.0
        letter = getattr(result, "letter", None) if result else None
        hand = getattr(result, "hand_detected", False) if result else False

        # After a confirmed rep we do NOT keep detecting into the void — we wait
        # for the user to click the next dot or the "Next rep" arrow.
        if self._confirmed:
            return

        now = time.monotonic()
        dt = 0.0 if self._last_t is None else min(max(now - self._last_t, 0.0), 0.2)
        self._last_t = now

        # A rep counts only while the correct letter is above the cleanliness
        # threshold (85%); it must be HELD for HOLD_SECONDS, not accepted on the first frame.
        correct = letter == self._target and conf >= config.CLEAN_REP_MIN_ACCURACY

        if correct:
            self._best_conf = max(self._best_conf, conf)
            self._held += dt
            self._set_confidence(conf)
            if self._held >= config.HOLD_SECONDS:
                self._confirm()
            else:
                remaining = max(config.HOLD_SECONDS - self._held, 0.0)
                self._set_status(f"Hold steady… {remaining:.1f}s", theme.PRIMARY)
        else:
            # Short dropouts (jitter) don't erase progress immediately — it decays slowly.
            self._held = max(0.0, self._held - dt * 1.5)
            self._set_confidence(conf if hand else 0.0)
            if hand and letter and letter != self._target:
                self._set_status(
                    f"Detected {letter} ({round(conf * 100)}%) — make the {self._target} shape",
                    "#C9A227",
                )
            elif hand and letter == self._target:
                self._set_status(
                    f"Almost — raise confidence above {round(config.CLEAN_REP_MIN_ACCURACY * 100)}%",
                    "#C9A227",
                )
            elif hand:
                self._set_status("Adjust your handshape", "#9A9A9A")
            else:
                self._set_status("Show your hand in frame", "#9A9A9A")

    def _confirm(self) -> None:
        # The gate is at the cleanliness threshold, so every confirmed rep is "clean".
        # Detection stops (confirmed) until the user moves to the next rep.
        self._confirmed = True
        self._set_confidence(self._best_conf)

        outcome = None
        try:
            outcome = self._record_rep(self._target, self._best_conf)
        except Exception:  # noqa: BLE001
            pass

        if outcome is not None:
            self._set_rep_dots(outcome.clean_reps)
            if outcome.just_mastered:
                self._set_status("Rep saved — letter mastered", theme.PRIMARY)
                self._show_complete(self._target)
            else:
                done = outcome.clean_reps
                self._set_status(
                    f"Rep {done} of {config.MASTER_CLEAN_REPS} saved.",
                    theme.PRIMARY,
                )
                self._next_rep_btn.show()
        else:
            self._set_status("Rep saved", theme.PRIMARY)
            self._next_rep_btn.show()

        self.progress_changed.emit()

    def _toggle_hand(self) -> None:
        mirrored = self._hand_btn.isChecked()
        self._target_skel.set_mirror(mirrored)
        self._hand_btn.setText("Left hand" if mirrored else "Right hand")

    def _show_complete(self, letter: str) -> None:
        self._ov_title.setText(f"Letter {letter} mastered")
        self._overlay.setGeometry(self.rect())
        self._overlay.raise_()
        self._overlay.show()
        self._center_overlay_card()

    def _reset_attempt(self) -> None:
        self._held = 0.0
        self._last_t = None
        self._best_conf = 0.0
        self._confirmed = False
        self._next_rep_btn.hide()
        self._set_confidence(0.0)
        self._set_status("Show your hand in frame", "#9A9A9A")

    def _next_letter(self) -> None:
        idx = self._queue.index(self._target)
        nxt = self._queue[(idx + 1) % len(self._queue)]
        self.set_target(nxt)

    def _set_confidence(self, value: float) -> None:
        self._conf_bar.set_value(value)
        self._conf_pct.setText(f"{round(value * 100)}%")

    def _set_status(self, text: str, color: str) -> None:
        solid = any(k in text for k in ("Correct", "Hold", "saved", "mastered"))
        dot = "●" if solid else "○"
        self._status_line.setText(f"{dot}  {text}")
        self._status_line.setStyleSheet(
            f"color:{color}; font-size:12px; font-weight:600;"
        )
