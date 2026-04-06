"""
recognize_attendance.py
=======================
Live Face Recognition + Attendance Logging Module
---------------------------------------------------
Loads the trained LBPH model, reads from the webcam in real time,
recognizes faces, and logs attendance to 'attendance.csv'.

Features:
  - Confidence threshold filtering (< 70 = known face)
  - Duplicate prevention: only one entry per person per day
  - Attendance saved with Name, ID, Date, Time columns

Usage:
    python recognize_attendance.py
"""

import cv2
import json
import os
import csv
from datetime import datetime

# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
CASCADE_PATH     = "haarcascade_frontalface_default.xml"
MODEL_PATH       = os.path.join("trainer", "trainer.yml")
NAMES_PATH       = os.path.join("trainer", "names.json")
ATTENDANCE_FILE  = "attendance.csv"
CONFIDENCE_LIMIT = 70   # Lower = stricter (0 = perfect match)

# ─────────────────────────────────────────────
# Validate prerequisites
# ─────────────────────────────────────────────
print("=" * 50)
print("   FACIAL RECOGNITION ATTENDANCE SYSTEM")
print("=" * 50)

for path, label in [(CASCADE_PATH, "Haar Cascade"), (MODEL_PATH, "Trained model"), (NAMES_PATH, "Names file")]:
    if not os.path.exists(path):
        print(f"[ERROR] {label} not found: '{path}'")
        if path == MODEL_PATH or path == NAMES_PATH:
            print("        Run 'train_model.py' first.")
        exit(1)

# ─────────────────────────────────────────────
# Load resources
# ─────────────────────────────────────────────
face_cascade = cv2.CascadeClassifier(CASCADE_PATH)
recognizer   = cv2.face.LBPHFaceRecognizer_create()
recognizer.read(MODEL_PATH)

with open(NAMES_PATH, "r") as f:
    names_dict = json.load(f)   # {str(id): name}

print("[INFO] Model and names loaded successfully.")
print(f"[INFO] Registered students: {list(names_dict.values())}")
print("[INFO] Press 'q' to quit.\n")

# ─────────────────────────────────────────────
# Attendance helpers
# ─────────────────────────────────────────────
def load_today_attendance() -> set:
    """Returns a set of names already marked present today."""
    today = datetime.now().strftime("%Y-%m-%d")
    marked = set()

    if not os.path.exists(ATTENDANCE_FILE):
        return marked

    with open(ATTENDANCE_FILE, "r", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("Date", "") == today:
                marked.add(row.get("Name", ""))

    return marked


def mark_attendance(name: str, student_id: str):
    """Appends an attendance record to CSV (with duplicate guard)."""
    now   = datetime.now()
    today = now.strftime("%Y-%m-%d")
    time  = now.strftime("%H:%M:%S")

    # Write header if file doesn't exist
    file_exists = os.path.exists(ATTENDANCE_FILE)
    with open(ATTENDANCE_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Name", "ID", "Date", "Time"])
        writer.writerow([name, student_id, today, time])

    print(f"[ATTENDANCE] ✅ {name} (ID: {student_id}) marked at {time} on {today}")


# ─────────────────────────────────────────────
# Start webcam + recognition loop
# ─────────────────────────────────────────────
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("[ERROR] Could not open webcam.")
    exit(1)

today_marked = load_today_attendance()
print(f"[INFO] Already marked today: {today_marked or 'None'}\n")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5, minSize=(30, 30))

    for (x, y, w, h) in faces:
        face_roi    = gray[y:y + h, x:x + w]
        pred_id, confidence = recognizer.predict(face_roi)

        if confidence < CONFIDENCE_LIMIT:
            # Known face
            student_id = str(pred_id)
            name       = names_dict.get(student_id, "Unknown")
            label_text = f"{name}  [{round(confidence, 1)}]"
            color      = (0, 200, 100)   # green

            # Mark attendance if not yet done today
            if name not in today_marked:
                mark_attendance(name, student_id)
                today_marked.add(name)

        else:
            # Unknown / low confidence
            label_text = f"Unknown  [{round(confidence, 1)}]"
            color      = (0, 0, 220)     # red

        # Draw bounding box and label
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        cv2.rectangle(frame, (x, y - 30), (x + w, y), color, cv2.FILLED)
        cv2.putText(frame, label_text, (x + 4, y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    # Status bar at top
    status = f"Present today: {', '.join(today_marked) if today_marked else 'None'}"
    cv2.putText(frame, status, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
    cv2.putText(frame, "Press 'q' to quit", (10, frame.shape[0] - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

    cv2.imshow("Facial Recognition Attendance System", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
print(f"\n[DONE] Session ended. Attendance saved to '{ATTENDANCE_FILE}'.")
