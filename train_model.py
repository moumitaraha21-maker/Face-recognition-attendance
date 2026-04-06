"""
train_model.py
==============
LBPH Face Recognizer Training Module
--------------------------------------
Reads all face images from 'dataset/', trains an LBPH face recognizer,
and saves the model to 'trainer/trainer.yml'.

Usage:
    python train_model.py
"""

import cv2
import numpy as np
import os
import json
from PIL import Image

# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
DATASET_DIR  = "dataset"
TRAINER_DIR  = "trainer"
MODEL_PATH   = os.path.join(TRAINER_DIR, "trainer.yml")
NAMES_PATH   = os.path.join(TRAINER_DIR, "names.json")

os.makedirs(TRAINER_DIR, exist_ok=True)

print("=" * 50)
print("   LBPH FACE RECOGNIZER TRAINING")
print("=" * 50)

# ─────────────────────────────────────────────
# Helper: load images and label from dataset/
# ─────────────────────────────────────────────
def get_images_and_labels(dataset_dir: str):
    """
    Reads every image in dataset/, converts to grayscale numpy array,
    extracts the student ID from the filename (User.<ID>.<num>.jpg),
    and returns (face_samples, ids).
    """
    image_paths = [
        os.path.join(dataset_dir, f)
        for f in os.listdir(dataset_dir)
        if f.lower().endswith(".jpg")
    ]

    if not image_paths:
        return [], []

    face_samples = []
    ids          = []

    for img_path in image_paths:
        # Filename format: User.<id>.<sample>.jpg
        basename = os.path.basename(img_path)
        parts    = basename.split(".")
        if len(parts) < 3:
            continue

        try:
            student_id = int(parts[1])
        except ValueError:
            continue

        # Open image as grayscale via PIL then convert to numpy
        pil_img   = Image.open(img_path).convert("L")
        img_array = np.array(pil_img, dtype=np.uint8)

        face_samples.append(img_array)
        ids.append(student_id)

    return face_samples, ids

# ─────────────────────────────────────────────
# Load data
# ─────────────────────────────────────────────
if not os.path.exists(DATASET_DIR) or not os.listdir(DATASET_DIR):
    print("[ERROR] No images found in 'dataset/'.")
    print("        Run 'capture_faces.py' first to collect face data.")
    exit(1)

print("[INFO] Loading face images from dataset/ ...")
faces, ids = get_images_and_labels(DATASET_DIR)

if not faces:
    print("[ERROR] No valid face images could be loaded.")
    exit(1)

print(f"[INFO] {len(faces)} face images loaded for {len(set(ids))} unique ID(s): {sorted(set(ids))}")

# ─────────────────────────────────────────────
# Train LBPH Recognizer
# ─────────────────────────────────────────────
print("[INFO] Training LBPH Face Recognizer ...")
recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.train(faces, np.array(ids))

# Save the model
recognizer.write(MODEL_PATH)
print(f"[DONE] Model saved to '{MODEL_PATH}'.")

# ─────────────────────────────────────────────
# Print registered names
# ─────────────────────────────────────────────
if os.path.exists(NAMES_PATH):
    with open(NAMES_PATH, "r") as f:
        names_dict = json.load(f)
    print("\n[INFO] Registered Students:")
    for sid, sname in names_dict.items():
        print(f"       ID {sid} → {sname}")
else:
    print("[WARNING] names.json not found. Run capture_faces.py to register students.")

print("\n[NEXT] Run 'python recognize_attendance.py' to start attendance marking.")
