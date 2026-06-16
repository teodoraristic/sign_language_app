"""
config.py

Central place for all tunable parameters and paths.
Instead of "magic numbers" scattered across the code, they live here
in one place and are easy to fine-tune.
"""

from pathlib import Path

# ----------------------------------------------------------------------
# Paths (absolute — work regardless of where the script is run from)
# ----------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).parent.parent

MODELS_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODELS_DIR / "model.pkl"
ENCODER_PATH = MODELS_DIR / "label_encoder.pkl"
HAND_LANDMARKER_PATH = MODELS_DIR / "hand_landmarker.task"

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw" / "asl_alphabet_train"
LANDMARKS_CSV = DATA_DIR / "processed" / "landmarks.csv"

# ----------------------------------------------------------------------
# MediaPipe / extraction
# ----------------------------------------------------------------------

NUM_LANDMARKS = 21
FEATURE_SIZE = NUM_LANDMARKS * 2  # 42 (x, y per point)
MIN_DETECTION_CONFIDENCE = 0.5

_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

# ----------------------------------------------------------------------
# Prediction / letter stabilization
# ----------------------------------------------------------------------

# Minimum confidence for a prediction to be considered at all
MIN_CONFIDENCE = 0.6
# Stricter threshold for INSTANT mode (confirm on the first frame)
INSTANT_MIN_CONFIDENCE = 0.75
# Above this the UI colors the letter green (visual feedback)
HIGH_CONFIDENCE = 0.7

# How long / how many frames to hold a sign for it to be confirmed
CONFIRM_AFTER = 0.8        # seconds (MODE_TIME)
CONFIRM_FRAMES = 10        # frames (MODE_FRAMES)
COOLDOWN_AFTER = 1.2       # pause before the same letter can be repeated

# Level 1 — single-letter exercise: how long to hold the sign before accepting a rep
HOLD_SECONDS = 0.8

# ----------------------------------------------------------------------
# Progress / mastery (Level 1)
# ----------------------------------------------------------------------

# A letter is "mastered" after this many clean reps
MASTER_CLEAN_REPS = 3
# A rep is "clean" if the confidence is above this threshold
CLEAN_REP_MIN_ACCURACY = 0.85

# How many recent sessions go into the average accuracy on the Home screen
SESSION_WINDOW = 7
# How many items in the "Recent activity" feed
RECENT_ACTIVITY_LIMIT = 10
# Level 3 (Common Words) unlocks when the average passes this threshold
LEVEL3_UNLOCK_RATIO = 0.80

# ----------------------------------------------------------------------
# Paths — database and reference handshapes
# ----------------------------------------------------------------------

DB_PATH = DATA_DIR / "signary.db"
REFERENCE_LANDMARKS_PATH = DATA_DIR / "processed" / "reference_landmarks.json"

# ----------------------------------------------------------------------
# Classifier training
# ----------------------------------------------------------------------

N_ESTIMATORS = 200
TEST_SIZE = 0.2
RANDOM_STATE = 42

# Classes skipped when building the dataset (motion or non-letters)
SKIP_CLASSES = {"del", "nothing", "space", "J", "Z"}
