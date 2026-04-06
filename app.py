"""
app.py  –  MouRec Facial Recognition Attendance System (Web Edition)
=====================================================================
Flask web server that provides:
  • Admin login / logout (session-based)
  • MJPEG webcam stream
  • Face-capture mode  (100 samples per student)
  • LBPH model training (background thread)
  • Real-time face recognition + attendance logging
  • REST API for status + attendance data
  • Excel export

Run:
    python app.py
Automatically opens http://localhost:5000 in Chrome.
"""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime
from functools import wraps

import cv2
import numpy as np
from flask import (Flask, Response, jsonify, redirect, render_template,
                   request, send_file, session, url_for)

# ─────────────────────────────────────────────
# App setup
# ─────────────────────────────────────────────
app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = "mourec-secret-2026"

# ─────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────
BASE_DIR        = os.path.dirname(os.path.abspath(__file__))
CASCADE_PATH    = os.path.join(BASE_DIR, "haarcascade_frontalface_default.xml")
TRAINER_DIR     = os.path.join(BASE_DIR, "trainer")
MODEL_PATH      = os.path.join(TRAINER_DIR, "trainer.yml")
NAMES_PATH      = os.path.join(TRAINER_DIR, "names.json")
DATASET_DIR     = os.path.join(BASE_DIR, "dataset")
ATTENDANCE_FILE = os.path.join(BASE_DIR, "attendance.csv")
EXCEL_FILE      = os.path.join(BASE_DIR, "attendance_report.xlsx")

os.makedirs(TRAINER_DIR, exist_ok=True)
os.makedirs(DATASET_DIR, exist_ok=True)

# ─────────────────────────────────────────────
# Admin credentials
# ─────────────────────────────────────────────
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

# ─────────────────────────────────────────────
# Global camera state
# ─────────────────────────────────────────────
camera_lock   = threading.Lock()
camera_thread = None        # Background thread
current_mode  = "idle"      # idle | capture | recognize | train
mode_status   = {"msg": "System ready.", "progress": 0, "done": False}

face_cascade = cv2.CascadeClassifier(CASCADE_PATH)

# Shared latest frame (bytes, already JPEG-encoded)
latest_frame_lock = threading.Lock()
latest_frame: bytes | None = None


# ═══════════════════════════════════════════════════════════════
#  CAMERA BACKGROUND THREAD
# ═══════════════════════════════════════════════════════════════

def camera_worker(mode: str, payload: dict):
    """
    Entry point for the background camera thread.
    mode: 'capture' | 'recognize'
    payload: dict with task-specific data
    """
    global current_mode, mode_status, latest_frame

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        mode_status = {"msg": "❌ Cannot open webcam.", "progress": 0, "done": True}
        return

    try:
        if mode == "capture":
            _capture_loop(cap, payload)
        elif mode == "recognize":
            _recognize_loop(cap)
    finally:
        cap.release()
        with camera_lock:
            global current_mode
            current_mode = "idle"


def _capture_loop(cap: cv2.VideoCapture, payload: dict):
    """Capture 100 face samples for a student."""
    global mode_status, latest_frame

    student_id   = payload["id"]
    student_name = payload["name"]
    target       = 100
    sample_num   = 0

    # Save name mapping
    names_dict = _load_names()
    names_dict[str(student_id)] = student_name
    _save_names(names_dict)

    while sample_num < target:
        ret, frame = cap.read()
        if not ret:
            break

        gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5, minSize=(30, 30))

        for (x, y, w, h) in faces:
            if sample_num >= target:
                break
            sample_num += 1
            face_img = gray[y:y + h, x:x + w]
            cv2.imwrite(f"{DATASET_DIR}/User.{student_id}.{sample_num}.jpg", face_img)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 200, 100), 2)
            cv2.putText(frame, f"{sample_num}/{target}", (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 100), 2)

        _add_overlay(frame, f"Capturing: {student_name}  [{sample_num}/{target}]")
        _push_frame(frame)

        mode_status = {"msg": f"Capturing {student_name}…", "progress": int(sample_num / target * 100), "done": False}

    mode_status = {"msg": f"✅ Captured {sample_num} images for {student_name}.", "progress": 100, "done": True}


def _recognize_loop(cap: cv2.VideoCapture):
    """Run LBPH recognition and mark attendance in real time."""
    global mode_status, latest_frame

    if not os.path.exists(MODEL_PATH) or not os.path.exists(NAMES_PATH):
        mode_status = {"msg": "❌ Model not found. Train first.", "progress": 0, "done": True}
        return

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(MODEL_PATH)
    names_dict   = _load_names()
    today_marked = _load_today_attendance()

    CONF_LIMIT = 70

    while current_mode == "recognize":
        ret, frame = cap.read()
        if not ret:
            break

        gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5, minSize=(30, 30))

        for (x, y, w, h) in faces:
            face_roi   = gray[y:y + h, x:x + w]
            pred_id, conf = recognizer.predict(face_roi)

            if conf < CONF_LIMIT:
                sid   = str(pred_id)
                name  = names_dict.get(sid, "Unknown")
                label = f"{name}  [{round(conf, 1)}]"
                color = (0, 210, 100)
                if name not in today_marked:
                    _mark_attendance(name, sid)
                    today_marked.add(name)
            else:
                name  = "Unknown"
                label = f"Unknown  [{round(conf, 1)}]"
                color = (0, 60, 220)

            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            cv2.rectangle(frame, (x, y - 30), (x + w, y), color, cv2.FILLED)
            cv2.putText(frame, label, (x + 4, y - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        present_str = ", ".join(today_marked) if today_marked else "None yet"
        _add_overlay(frame, f"Present today: {present_str}")
        _push_frame(frame)

        mode_status = {"msg": f"Recognizing… Present: {len(today_marked)}", "progress": -1, "done": False}


# ─────────────────────────────────────────────
# Frame helpers
# ─────────────────────────────────────────────
def _add_overlay(frame, text: str):
    """Add a status bar at the top of a frame."""
    cv2.rectangle(frame, (0, 0), (frame.shape[1], 36), (20, 20, 30), cv2.FILLED)
    cv2.putText(frame, text, (10, 24),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 220, 80), 2)


def _push_frame(frame):
    """JPEG-encode frame and store as latest_frame for MJPEG clients."""
    global latest_frame
    ret, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
    if ret:
        with latest_frame_lock:
            latest_frame = buf.tobytes()


def _idle_frame_generator():
    """When no camera thread is running, produce a static placeholder."""
    placeholder = np.zeros((360, 640, 3), dtype=np.uint8)
    cv2.putText(placeholder, "MouRec", (200, 150),
                cv2.FONT_HERSHEY_SIMPLEX, 2.5, (35, 130, 240), 4)
    cv2.putText(placeholder, "Camera not active", (170, 220),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (120, 120, 120), 2)
    _, buf = cv2.imencode(".jpg", placeholder)
    return buf.tobytes()


# ─────────────────────────────────────────────
# Attendance helpers
# ─────────────────────────────────────────────
def _load_today_attendance() -> set:
    today = datetime.now().strftime("%Y-%m-%d")
    marked: set = set()
    if not os.path.exists(ATTENDANCE_FILE):
        return marked
    with open(ATTENDANCE_FILE, newline="") as f:
        for row in csv.DictReader(f):
            if row.get("Date") == today:
                marked.add(row.get("Name", ""))
    return marked


def _mark_attendance(name: str, sid: str):
    now   = datetime.now()
    today = now.strftime("%Y-%m-%d")
    time_ = now.strftime("%H:%M:%S")
    exists = os.path.exists(ATTENDANCE_FILE)
    with open(ATTENDANCE_FILE, "a", newline="") as f:
        w = csv.writer(f)
        if not exists:
            w.writerow(["Name", "ID", "Date", "Time"])
        w.writerow([name, sid, today, time_])


def _load_names() -> dict:
    if os.path.exists(NAMES_PATH):
        with open(NAMES_PATH) as f:
            return json.load(f)
    return {}


def _save_names(data: dict):
    os.makedirs(TRAINER_DIR, exist_ok=True)
    with open(NAMES_PATH, "w") as f:
        json.dump(data, f, indent=4)


# ─────────────────────────────────────────────
# Auth decorator
# ─────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return decorated


# ═══════════════════════════════════════════════════════════════
#  ROUTES – Pages
# ═══════════════════════════════════════════════════════════════

@app.route("/")
def index():
    if not session.get("logged_in"):
        return redirect(url_for("login_page"))
    role = session.get("role")
    if role == "teacher":
        return redirect(url_for("teacher_panel"))
    elif role == "student":
        return redirect(url_for("student_dashboard"))
    return redirect(url_for("login_page"))


@app.route("/teacher")
@login_required
def teacher_panel():
    if session.get("role") != "teacher":
        return redirect(url_for("index"))
    return render_template("teacher_panel.html")


@app.route("/student")
@login_required
def student_dashboard():
    if session.get("role") != "student":
        return redirect(url_for("index"))
    return render_template("student_dashboard.html")


@app.route("/recognize")
@login_required
def attendance_check():
    # Only teachers can see the full panel, but we might allow a dedicated kiosk mode
    return render_template("attendance_check.html")


@app.route("/login", methods=["GET", "POST"])
def login_page():
    error = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        # Teacher Login
        if username == ADMIN_USER and password == ADMIN_PASS:
            session["logged_in"] = True
            session["user"]      = username
            session["role"]      = "teacher"
            return redirect(url_for("index"))

        # Student Login (Username is ID, Password is ID for simplicity or just check ID exists)
        names_dict = _load_names()
        if username in names_dict and password == username:
            session["logged_in"] = True
            session["user"]      = names_dict[username]
            session["student_id"] = username
            session["role"]      = "student"
            return redirect(url_for("index"))

        error = "Invalid credentials. Students: use your ID as both login and password."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login_page"))


# ═══════════════════════════════════════════════════════════════
#  ROUTES – Video Feed
# ═══════════════════════════════════════════════════════════════

def _generate_mjpeg():
    """Generator that yields MJPEG frames for the /video_feed endpoint."""
    while True:
        with latest_frame_lock:
            frame = latest_frame

        if frame is None:
            frame = _idle_frame_generator()

        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n")
        time.sleep(0.04)   # ~25 fps cap


@app.route("/video_feed")
@login_required
def video_feed():
    return Response(_generate_mjpeg(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


# ═══════════════════════════════════════════════════════════════
#  API – Camera control
# ═══════════════════════════════════════════════════════════════

def _start_bg_thread(mode: str, payload: dict = {}):
    global camera_thread, current_mode, mode_status
    if camera_thread and camera_thread.is_alive():
        return False, "Camera already in use."
    current_mode = mode
    mode_status  = {"msg": "Starting…", "progress": 0, "done": False}
    camera_thread = threading.Thread(
        target=camera_worker, args=(mode, payload), daemon=True)
    camera_thread.start()
    return True, "Started."


@app.route("/api/capture/start", methods=["POST"])
@login_required
def api_capture_start():
    data = request.get_json() or {}
    sid  = data.get("id", "").strip()
    name = data.get("name", "").strip()
    if not sid or not name:
        return jsonify(ok=False, msg="ID and Name are required.")
    ok, msg = _start_bg_thread("capture", {"id": sid, "name": name})
    return jsonify(ok=ok, msg=msg)


@app.route("/api/recognize/start", methods=["POST"])
@login_required
def api_recognize_start():
    global current_mode
    if not os.path.exists(MODEL_PATH):
        return jsonify(ok=False, msg="Model not found. Train first.")
    ok, msg = _start_bg_thread("recognize")
    return jsonify(ok=ok, msg=msg)


@app.route("/api/recognize/stop", methods=["POST"])
@login_required
def api_recognize_stop():
    global current_mode
    current_mode = "idle"
    return jsonify(ok=True, msg="Recognition stopped.")


@app.route("/api/status")
@login_required
def api_status():
    return jsonify(mode=current_mode, **mode_status)


# ═══════════════════════════════════════════════════════════════
#  API – Training
# ═══════════════════════════════════════════════════════════════

def _run_training():
    """Train LBPH model in a background thread (no webcam needed)."""
    global mode_status, current_mode
    current_mode = "train"
    mode_status  = {"msg": "Training…", "progress": 10, "done": False}
    try:
        from PIL import Image
        image_paths = [
            os.path.join(DATASET_DIR, f)
            for f in os.listdir(DATASET_DIR)
            if f.lower().endswith(".jpg")
        ]
        if not image_paths:
            mode_status = {"msg": "❌ No images in dataset/.", "progress": 0, "done": True}
            return

        faces, ids = [], []
        for p in image_paths:
            parts = os.path.basename(p).split(".")
            if len(parts) < 3:
                continue
            try:
                sid = int(parts[1])
            except ValueError:
                continue
            img   = Image.open(p).convert("L")
            arr   = np.array(img, dtype=np.uint8)
            faces.append(arr)
            ids.append(sid)

        mode_status = {"msg": "Training model…", "progress": 50, "done": False}
        recognizer = cv2.face.LBPHFaceRecognizer_create()
        recognizer.train(faces, np.array(ids))
        recognizer.write(MODEL_PATH)
        mode_status = {"msg": f"✅ Model trained with {len(set(ids))} student(s).", "progress": 100, "done": True}
    except Exception as e:
        mode_status = {"msg": f"❌ Training error: {e}", "progress": 0, "done": True}
    finally:
        current_mode = "idle"


@app.route("/api/train", methods=["POST"])
@login_required
def api_train():
    if current_mode not in ("idle",):
        return jsonify(ok=False, msg="Camera busy. Stop recognition first.")
    t = threading.Thread(target=_run_training, daemon=True)
    t.start()
    return jsonify(ok=True, msg="Training started…")


# ═══════════════════════════════════════════════════════════════
#  API – Attendance data
# ═══════════════════════════════════════════════════════════════

@app.route("/api/attendance")
@login_required
def api_attendance():
    rows = []
    today = datetime.now().strftime("%Y-%m-%d")
    today_set: set = set()
    if os.path.exists(ATTENDANCE_FILE):
        with open(ATTENDANCE_FILE, newline="") as f:
            for row in csv.DictReader(f):
                rows.append(row)
                if row.get("Date") == today:
                    today_set.add(row.get("Name", ""))

    registered = len(_load_names())
    student_id = session.get("student_id")
    role = session.get("role")

    # If student, filter by their ID
    if role == "student" and student_id:
        rows = [r for r in rows if str(r.get("ID")) == str(student_id)]
        today_set = {r.get("Name", "") for r in rows if r.get("Date") == today}

    return jsonify(
        rows=list(reversed(rows)),
        total=len(rows),
        today=len(today_set),
        registered=registered,
    )


@app.route("/api/attendance/daily")
@login_required
def api_attendance_daily():
    """Return a list of all registered students and their status for today."""
    names_dict = _load_names()
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Load today's marks: { ID: Time }
    today_marks = {}
    if os.path.exists(ATTENDANCE_FILE):
        with open(ATTENDANCE_FILE, newline="") as f:
            for row in csv.DictReader(f):
                if row.get("Date") == today:
                    today_marks[str(row.get("ID"))] = row.get("Time")

    results = []
    # IDs in names_dict are strings
    for sid, name in names_dict.items():
        time_marked = today_marks.get(sid)
        results.append({
            "id": sid,
            "name": name,
            "status": "Present" if time_marked else "Absent",
            "time": time_marked or "-"
        })

    # Sort: Present first, then by name
    results.sort(key=lambda x: (x["status"] != "Present", x["name"]))

    return jsonify(results=results, date=today)


@app.route("/api/export")
@login_required
def api_export():
    if not os.path.exists(ATTENDANCE_FILE):
        return jsonify(ok=False, msg="No attendance data yet."), 400
    try:
        import pandas as pd
        df = pd.read_csv(ATTENDANCE_FILE)
        df.to_excel(EXCEL_FILE, index=False)
        return send_file(EXCEL_FILE, as_attachment=True,
                         download_name="attendance_report.xlsx")
    except Exception as e:
        return jsonify(ok=False, msg=str(e)), 500


# ═══════════════════════════════════════════════════════════════
#  Entry point – auto-open Chrome
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    port = 5000
    url  = f"http://localhost:{port}"

    # Open Chrome after a short delay (so Flask has time to start)
    def _open_browser():
        time.sleep(1.5)
        chrome_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe"),
        ]
        for chrome in chrome_paths:
            if os.path.exists(chrome):
                subprocess.Popen([chrome, url])
                return
        # Fallback: use webbrowser module
        import webbrowser
        webbrowser.open(url)

    threading.Thread(target=_open_browser, daemon=True).start()

    print(f"\n{'='*50}")
    print(f"  🎓  MouRec  –  starting on {url}")
    print(f"{'='*50}\n")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
