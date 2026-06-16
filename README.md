# Sign Language Learning App

Desktop application for learning ASL sign language with camera-based gesture recognition.

## Technologies

- **MediaPipe** — detection and extraction of 21 hand landmarks
- **scikit-learn** — Random Forest classifier
- **OpenCV** — camera and image processing
- **PySide6** — desktop UI
- **SQLite** — user progress tracking

## Getting started

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Download the dataset

Download the **ASL Alphabet** dataset from Kaggle:
https://www.kaggle.com/datasets/grassknoted/asl-alphabet

Unzip it so that the structure is:
```
data/raw/asl_alphabet_train/
    A/   (3000 images)
    B/
    ...
    Y/
```

> **Note:** Classes `J` and `Z` are skipped because they involve motion (not a static gesture).

### 3. Build the landmark dataset

```bash
cd sign_language_app
python scripts/build_dataset.py
```

Output: `data/processed/landmarks.csv` (~64k rows, ~43 columns)

### 4. Train the classifier

```bash
python scripts/train_classifier.py
```

Output: `models/model.pkl` and `models/label_encoder.pkl`  
Expected accuracy: >95% on the test set

### 5. Live test with the camera

```bash
python src/live_demo.py --mode 1
```

### 6. Desktop application (PySide6 UI)

```bash
python scripts/seed_demo.py   # optional: demo progress for display
python src/app.py
```

Screens: **Home** (dashboard, streak, average accuracy), **Alphabet**
(grid with per-letter status) and **Practice** (reference handshape + live
camera with recognition and hold-to-confirm rep logging).

## Project structure

```
sign_language_app/
├── src/
│   ├── config.py               # All constants and paths in one place
│   ├── landmark_extractor.py   # MediaPipe pipeline, normalization
│   ├── predictor.py            # GesturePredictor API
│   ├── live_demo.py            # Live test with the camera (UI loop)
│   ├── level1/                 # Single-letter exercise
│   │   └── letter_exercise.py
│   └── level2/                 # Fingerspelling — building words
│       └── word_builder.py
├── scripts/
│   ├── build_dataset.py        # Images → CSV landmarks
│   └── train_classifier.py     # Training + evaluation
├── data/
│   ├── raw/                    # Kaggle dataset (not in git)
│   └── processed/              # landmarks.csv
├── models/                     # model.pkl, label_encoder.pkl
├── tests/
└── requirements.txt
```

## Recognition architecture

```
Frame (camera)
    ↓
MediaPipe Hand Landmarker
    ↓
21 points (x, y, z)
    ↓
Normalization (relative to wrist, scaling)
    ↓
42 features (21×2, without z)
    ↓
Random Forest Classifier
    ↓
(letter, probability)
```
