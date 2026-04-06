# Facial Recognition Attendance System

A fully automated attendance management system using **Python + OpenCV** that recognizes faces via webcam and logs attendance to a CSV/Excel file.

---

## 📁 Project Structure

```
Face recognization/
│
├── dataset/                        ← Face images (auto-created)
├── trainer/                        ← Trained model + names map (auto-created)
│   ├── trainer.yml
│   └── names.json
│
├── haarcascade_frontalface_default.xml
├── capture_faces.py                ← Step 1: Register a student
├── train_model.py                  ← Step 2: Train the model
├── recognize_attendance.py         ← Step 3: Auto-mark attendance
├── main_gui.py                     ← Optional: Full GUI dashboard
├── attendance.csv                  ← Auto-generated attendance log
├── attendance_report.xlsx          ← Exported Excel report (optional)
├── requirements.txt
└── README.md
```

---

## ⚙️ Installation

```bash
pip install -r requirements.txt
```

> Requires Python 3.8+

---

## 🚀 Quick Start (Command Line)

### Step 1 – Register a Student
```bash
python capture_faces.py
```
- Enter the Student ID and Name when prompted.
- Look at the webcam — **100 face images** will be captured automatically.
- Press `q` to quit early.

### Step 2 – Train the Model
```bash
python train_model.py
```
- Reads all images from `dataset/` and trains the LBPH recognizer.
- Saves model to `trainer/trainer.yml`.

### Step 3 – Start Attendance
```bash
python recognize_attendance.py
```
- Opens webcam and recognizes faces in real time.
- Marks attendance in `attendance.csv` (one entry per person per day).
- Press `q` to quit.

---

## 🖥️ GUI Dashboard

```bash
python main_gui.py
```

**Login credentials:**
| Field    | Value      |
|----------|----------- |
| Username | `admin`    |
| Password | `admin123` |

**Dashboard features:**
| Button              | Action                                       |
|---------------------|----------------------------------------------|
| 📷 Capture Faces    | Launch face dataset capture                  |
| 🧠 Train Model      | Retrain LBPH model                           |
| 🎥 Start Recognition| Begin live attendance marking                |
| 🔄 Refresh Table    | Reload attendance.csv into the table         |
| 📤 Export to Excel  | Save attendance to `attendance_report.xlsx`  |

---

## 📋 Attendance CSV Format

```
Name, ID, Date, Time
Alice Smith, 1, 2026-02-21, 09:12:45
Bob Jones,   2, 2026-02-21, 09:14:03
```

---

## 🔒 Notes

- **Duplicate prevention**: Each person is marked at most **once per day**.
- **Confidence threshold**: Faces are recognized only when confidence is **< 70** (lower = stricter).
- To add more students, run `capture_faces.py` again and then re-run `train_model.py`.

---

## 🛠️ Technologies

- Python 3.8+
- OpenCV (`opencv-contrib-python`)
- NumPy
- Pandas
- Pillow
- Tkinter (built-in)
- openpyxl (for Excel export)
