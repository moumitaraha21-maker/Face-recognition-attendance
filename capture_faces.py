"""
capture_faces.py
================
Face Dataset Creation Module
-----------------------------
Captures 100 face images per person from the webcam and saves them to the
'dataset/' folder for later training.

Usage:
    python capture_faces.py
    └── Enter Student ID and Name when prompted.
"""

import cv2
import os

# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
DATASET_DIR = "dataset"
CASCADE_PATH = "haarcascade_frontalface_default.xml"
SAMPLE_COUNT = 100       # Number of face images to capture per person

# ─────────────────────────────────────────────
# Setup
# ─────────────────────────────────────────────
os.makedirs(DATASET_DIR, exist_ok=True)

face_cascade = cv2.CascadeClassifier(CASCADE_PATH)
if face_cascade.empty():
    print(f"[ERROR] Could not load Haar Cascade from '{CASCADE_PATH}'.")
    print("        Make sure 'haarcascade_frontalface_default.xml' is in the project root.")
    exit(1)

# ─────────────────────────────────────────────
# Get student info
# ─────────────────────────────────────────────
print("=" * 50)
print("   FACE DATASET CAPTURE")
print("=" * 50)
student_id   = input("Enter Student ID   : ").strip()
student_name = input("Enter Student Name : ").strip()

if not student_id or not student_name:
    print("[ERROR] Student ID and Name cannot be empty.")
    exit(1)

# Sanitise name for file naming (replace spaces with underscores)
safe_name = student_name.replace(" ", "_")

# Save name mapping so train_model can use it
names_file = os.path.join("trainer", "names.json")
os.makedirs("trainer", exist_ok=True)

import json

# Load or initialise names dict
if os.path.exists(names_file):
    with open(names_file, "r") as f:
        names_dict = json.load(f)
else:
    names_dict = {}

names_dict[str(student_id)] = student_name

with open(names_file, "w") as f:
    json.dump(names_dict, f, indent=4)

print(f"\n[INFO] Capturing faces for: {student_name} (ID: {student_id})")
print("[INFO] Look at the camera. Press 'q' to quit early.\n")

# ─────────────────────────────────────────────
# Start webcam capture
# ─────────────────────────────────────────────
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("[ERROR] Could not open webcam. Check your camera connection.")
    exit(1)

sample_num = 0

while True:
    ret, frame = cap.read()
    if not ret:
        print("[ERROR] Failed to read from webcam.")
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Detect faces
    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.3,
        minNeighbors=5,
        minSize=(30, 30)
    )

    for (x, y, w, h) in faces:
        sample_num += 1

        # Save face ROI as grayscale image
        face_img = gray[y:y + h, x:x + w]
        filename  = f"{DATASET_DIR}/User.{student_id}.{sample_num}.jpg"
        cv2.imwrite(filename, face_img)

        # Draw rectangle and sample counter on frame
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 200, 100), 2)
        cv2.putText(frame, f"Sample: {sample_num}/{SAMPLE_COUNT}",
                    (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 100), 2)

    cv2.putText(frame, f"Capturing: {student_name}  [{sample_num}/{SAMPLE_COUNT}]",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
    cv2.imshow("Face Capture – Press 'q' to quit", frame)

    # Stop when enough samples are collected or user presses 'q'
    if sample_num >= SAMPLE_COUNT or cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()

print(f"\n[DONE] Captured {sample_num} images for '{student_name}'.")
print(f"       Images saved in '{DATASET_DIR}/' folder.")
print("       Run 'python train_model.py' to retrain the model.")
