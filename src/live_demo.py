"""
live_demo.py

Live test with the camera — visualizes predictions and builds a word.
Kept separate from predictor.py so GesturePredictor stays a clean API without UI code.

Three letter-confirmation modes:
  --mode 1  Hold 0.4s (time-based)
  --mode 2  10 consecutive frames
  --mode 3  Instant + cooldown

Run from sign_language_app/:
    python src/live_demo.py --mode 1

Keys: 'q' quit | 'b' backspace | 'r' reset | 'space' space
"""

import argparse

import cv2

import config
from predictor import GesturePredictor
from level2.word_builder import WordBuilder


def _make_builder(mode: int, on_confirmed) -> WordBuilder:
    """Create a WordBuilder configured according to the selected confirmation mode."""
    if mode == 1:
        return WordBuilder(
            mode=WordBuilder.MODE_TIME,
            confirm_after=0.4,
            cooldown_after=0.8,
            min_confidence=config.MIN_CONFIDENCE,
            on_letter_confirmed=on_confirmed,
        )
    if mode == 2:
        return WordBuilder(
            mode=WordBuilder.MODE_FRAMES,
            confirm_frames=config.CONFIRM_FRAMES,
            cooldown_after=0.8,
            min_confidence=config.MIN_CONFIDENCE,
            on_letter_confirmed=on_confirmed,
        )
    return WordBuilder(
        mode=WordBuilder.MODE_INSTANT,
        cooldown_after=0.8,
        min_confidence=config.INSTANT_MIN_CONFIDENCE,
        on_letter_confirmed=on_confirmed,
    )


def _draw(frame, result, builder, mode: int) -> None:
    """Draw the prediction, progress bar and current word onto the frame."""
    h, w = frame.shape[:2]

    # Progress bar at the bottom
    prog = builder.progress
    cv2.rectangle(frame, (0, h - 12), (int(w * prog), h), (0, 200, 100), -1)

    # Currently detected letter
    if result.hand_detected and result.letter:
        color = (0, 255, 0) if result.confidence > config.HIGH_CONFIDENCE else (0, 200, 200)
        cv2.putText(frame, f"{result.letter}  {result.confidence:.0%}",
                    (30, 70), cv2.FONT_HERSHEY_SIMPLEX, 2.2, color, 3)
        for i, (ltr, conf) in enumerate(result.top3[1:], 1):
            cv2.putText(frame, f"{ltr} {conf:.0%}",
                        (30, 70 + i * 36), cv2.FONT_HERSHEY_SIMPLEX, 0.9,
                        (180, 180, 180), 2)
    else:
        cv2.putText(frame, "---", (30, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 2, (60, 60, 200), 3)

    # Candidate + percentage
    if builder.candidate and prog > 0:
        cv2.putText(frame, f"[ {builder.candidate} {int(prog * 100)}% ]",
                    (30, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 230, 120), 2)

    # Current word
    cv2.rectangle(frame, (0, h - 90), (w, h - 55), (30, 30, 30), -1)
    cv2.putText(frame, builder.current_word or "_",
                (10, h - 62), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 2)

    # Mode label
    cv2.putText(frame, f"Mode {mode}", (w - 130, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 0), 2)


def main():
    parser = argparse.ArgumentParser(description="ASL live test")
    parser.add_argument(
        "--mode", type=int, choices=[1, 2, 3], default=1,
        help="1=time(0.4s)  2=frames(10)  3=instant+cooldown",
    )
    args = parser.parse_args()

    mode_labels = {
        1: "MODE 1: Hold 0.4s",
        2: "MODE 2: 10 consecutive frames (~0.33s at 30fps)",
        3: "MODE 3: Instant + cooldown 0.8s",
    }
    print(f"Starting: {mode_labels[args.mode]}")
    print("  'q' quit | 'b' backspace | 'r' reset | 'space' space")

    builder = _make_builder(
        args.mode,
        on_confirmed=lambda l: print(f"  + {l}  ->  {builder.current_word}"),
    )
    predictor = GesturePredictor(stream_mode=True)
    cap = cv2.VideoCapture(0)

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            result = predictor.predict(frame)
            if result.hand_detected and result.letter:
                builder.update(result.letter, result.confidence)
            else:
                builder.update(None)

            _draw(frame, result, builder, args.mode)
            cv2.imshow("ASL Predictor", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            elif key == ord(" "):
                builder.add_space()
            elif key == ord("b"):
                builder.backspace()
                print(f"  <- {builder.current_word!r}")
            elif key == ord("r"):
                builder.reset()
                print("  Reset.")
            elif cv2.getWindowProperty("ASL Predictor", cv2.WND_PROP_VISIBLE) < 1:
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()
        predictor.close()
        print(f"\nFinal word: {builder.current_word!r}")


if __name__ == "__main__":
    main()
