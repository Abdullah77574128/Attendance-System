# Face Attendance System

A local face-recognition attendance system built with FastAPI, InsightFace, OpenCV, and a simple React/Vite frontend.

The current UI is intentionally minimal. It only exposes:

- Student registration
- Photo or camera-frame attendance
- Recognition threshold control

The backend still contains extra API utilities for debugging, matcher reloads, threshold tuning, and multi-frame sessions, but the visible frontend is kept simple for day-to-day use.

## What The App Does

1. Register a student with multiple face photos.
2. The backend detects the face, checks quality, creates face embeddings, and stores them locally.
3. Upload a classroom photo or capture one frame from the browser camera.
4. The backend detects faces in the attendance image and compares them against registered student embeddings.
5. The UI displays the recognized student IDs.
6. The threshold slider controls how strict the recognition matching should be.

## Tech Stack

Backend:

- Python
- FastAPI
- InsightFace
- ONNX Runtime
- OpenCV
- NumPy / SciPy / scikit-learn

Frontend:

- React
- Vite

Storage:

- Local files under `data/`
- No database
- No authentication

## Project Structure

```text
app/
  api/           FastAPI endpoints and dependency state
  core/          face detection, quality checks, embedding, matching, attendance logic
  models/        Pydantic response/request schemas
  storage/       embedding save/load helpers
  utils/         image loading, normalization, augmentation helpers

frontend/
  src/
    components/  small reusable React components
    lib/         frontend API wrapper
  dist/          production frontend build served by FastAPI

scripts/
  register_student.py   CLI registration helper
  tune_threshold.py     validation-set threshold tuning helper

data/
  embeddings/           saved student embedding `.npy` files
  registered/           copied registration images and metadata
  class_images/         attendance input images and annotated output images
  attendance_logs/      attendance result JSON logs
  validation_set/       optional threshold tuning dataset
  matcher_settings.json persisted threshold and margin settings

run.py                  backend entrypoint
run-all-windows.ps1     terminal launcher for Windows backend + frontend
run all windows.bat     Windows launcher, also supports terminal mode
run all.bat             WSL-based launcher
requirements.txt        backend dependencies
```

## Quick Start On Windows

From PowerShell in the project root:

```powershell
.\run-all-windows.ps1
```

If dependencies are already installed:

```powershell
.\run-all-windows.ps1 -NoInstall
```

Open:

```text
http://localhost:5173
```

This starts:

- FastAPI backend on `http://localhost:8000`
- Vite frontend on `http://localhost:5173`

The launcher waits for the backend health endpoint before starting the frontend.

## Windows Batch Launcher

Double-click:

```text
run all windows.bat
```

Or run terminal mode:

```powershell
& ".\run all windows.bat" terminal
```

The Windows launcher creates `.venv-win` using Python 3.11 when needed. Python 3.10 or 3.11 is recommended because the InsightFace/ONNX/OpenCV stack is more reliable there than on newer Python versions.

## Quick Start On Linux / WSL

From the repo root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cd frontend
npm install
npm run build
cd ..
python run.py
```

Open:

```text
http://localhost:8000
```

## Frontend Dev Mode

Terminal 1:

```bash
cd /path/to/repo
source .venv/bin/activate
python run.py
```

Terminal 2:

```bash
cd /path/to/repo/frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

Vite proxies `/api` calls to the backend at `http://127.0.0.1:8000`.

## Backend Only

Windows:

```powershell
.\.venv-win\Scripts\activate
python run.py
```

Linux / WSL:

```bash
source .venv/bin/activate
python run.py
```

Open API docs:

```text
http://localhost:8000/docs
```

## How Registration Works

The UI requires multiple face photos for one student.

Backend flow:

1. `POST /api/v1/register/student` receives `student_id`, optional `student_name`, and uploaded images.
2. The backend requires at least `REQUIRED_REAL_IMAGES`, currently 5 images.
3. Each image is loaded, resized, normalized, and passed to InsightFace.
4. Face quality is checked using detection confidence, face size, and blur checks.
5. Good faces are converted into 512-dimensional embeddings.
6. Image augmentations are used to build a stronger embedding set.
7. The backend saves exactly `EMBEDDINGS_PER_STUDENT`, currently 15 embeddings, plus a mean embedding.
8. Embeddings are stored in `data/embeddings/{student_id}.npy`.
9. Accepted registration images are copied to `data/registered/{student_id}/`.
10. Optional name metadata is saved in `data/registered/{student_id}/metadata.txt`.

If too few good embeddings are created, registration fails and the backend returns reasons such as no face detected, poor quality, blur, or too-small face.

## How Attendance Works

The simplified UI supports single-image attendance.

You can provide the attendance image in either way:

- Upload a classroom photo.
- Start the camera and capture one video frame.

Backend flow:

1. `POST /api/v1/attendance/group` receives the image.
2. The backend detects all faces in that image.
3. Low-quality or too-small faces are skipped.
4. Each remaining face is converted into an embedding.
5. The embedding is compared against all stored student embeddings.
6. Recognized student IDs are returned to the UI.
7. The original image, annotated image, and JSON log are saved locally.

Saved attendance files:

```text
data/class_images/YYYYMMDD/
data/attendance_logs/
```

## Threshold Control

The UI includes a `Recognition Threshold` card.

Threshold controls how strict recognition is:

- Lower threshold means easier matching and fewer missed recognitions.
- Lower threshold also increases false-positive risk.
- Higher threshold means stricter matching and fewer false positives.
- Higher threshold may miss students in blurry, angled, or low-light images.

The frontend calls:

```text
GET /api/v1/matcher/settings
PUT /api/v1/matcher/settings
```

The backend applies the threshold to the live `FaceMatcher`, so attendance uses the saved value immediately.

Settings are persisted in:

```text
data/matcher_settings.json
```

Example:

```json
{
  "threshold": 0.5,
  "margin": 0.1
}
```

The simplified UI only edits threshold. The backend still keeps margin because matching uses both threshold and top-2 margin.

## Matching Logic

Each registered student has stored face embeddings. During attendance:

1. Query face embedding is normalized.
2. Backend computes cosine similarity against the embedding gallery.
3. The best match must be greater than or equal to `threshold`.
4. If the second-best match belongs to a different student, the best score must also beat it by at least `margin`.
5. If the match passes both checks, the student ID is returned.
6. Otherwise the face is treated as unknown.

## Data Storage

The app creates and uses this local data layout:

```text
data/
  embeddings/
  validation_set/
  registered/
  class_images/
  attendance_logs/
  matcher_settings.json
```

Folder meanings:

- `embeddings/`: `.npy` embedding gallery files, one per student.
- `registered/`: accepted student registration images and optional metadata.
- `class_images/`: attendance input images and annotated images.
- `attendance_logs/`: JSON logs for attendance runs.
- `validation_set/`: optional data for backend threshold tuning.
- `matcher_settings.json`: persisted threshold and margin.

## Main API Endpoints

Used by the simplified frontend:

- `POST /api/v1/register/student`
- `POST /api/v1/attendance/group`
- `GET /api/v1/matcher/settings`
- `PUT /api/v1/matcher/settings`

Useful backend endpoints:

- `GET /api/v1/students`
- `POST /api/v1/attendance/debug`
- `POST /api/v1/matcher/reload`
- `GET /api/v1/health`

Extra backend endpoints still present:

- `POST /api/v1/attendance/start`
- `POST /api/v1/attendance/{session_id}/frame`
- `POST /api/v1/attendance/{session_id}/finish`
- `POST /api/v1/tune`

Interactive docs:

```text
http://localhost:8000/docs
```

## Webcam Notes

The frontend uses:

```text
navigator.mediaDevices.getUserMedia
```

Camera requirements:

- Use `localhost` or another secure browser context.
- Allow camera permission in the browser.
- Close other apps that may be using the camera.
- Chrome or Edge usually work best on Windows.

The camera frame is converted to a JPEG file in the browser and sent to the same backend attendance endpoint as uploaded photos.

## Validation And Tuning

The backend has a threshold tuning endpoint, but it is not shown in the simplified UI.

Validation data should be placed like this:

```text
data/validation_set/
  person_1/
    img1.jpg
    img2.jpg
  person_2/
    img1.jpg
    img2.jpg
```

The tuning code computes:

- positive similarities from same-person pairs
- negative similarities from different-person pairs
- ROC-based recommended threshold
- percentile-based recommended margin

Endpoint:

```text
POST /api/v1/tune
```

## Useful Commands

Backend compile check:

```powershell
.\.venv-win\Scripts\python.exe -m compileall app
```

Frontend build:

```powershell
cd frontend
npm run build
```

Frontend dev:

```powershell
cd frontend
npm run dev
```

Run both from terminal on Windows:

```powershell
.\run-all-windows.ps1 -NoInstall
```

## Troubleshooting

### Backend does not start

Check:

- Python version is 3.10 or 3.11.
- `.venv-win` or `.venv` exists and dependencies are installed.
- Port `8000` is free.
- `requirements.txt` installed successfully.

### Frontend does not start

Check:

- Node.js is installed.
- `npm install` was run inside `frontend`.
- Port `5173` is free.

### Vite shows `ECONNREFUSED 127.0.0.1:8000`

The frontend cannot reach the backend.

Fix:

- Make sure FastAPI is running on port `8000`.
- Use `run-all-windows.ps1`, which waits for backend health before starting Vite.
- If a previous run is stuck, stop existing Python/Node processes using ports `8000` or `5173`.

### Registration fails

Common causes:

- Fewer than 5 images were uploaded.
- Face is blurry.
- Face is too small.
- Image has bad lighting.
- Face is heavily angled or hidden.
- No face was detected.

Use clear, front-facing images for best results.

### Attendance recognizes no one

Possible causes:

- No students are registered.
- The registered photos were low quality.
- Attendance image is blurry or too far away.
- Face size in the classroom image is too small.
- Threshold is too strict.

Try lowering the threshold slightly and rerun attendance.

### Attendance has false matches

Possible causes:

- Threshold is too low.
- Registration images are not distinctive enough.
- Multiple students look similar and margin rejects are not strict enough.

Try increasing threshold.

### Webcam button does nothing

Check:

- Browser camera permission.
- Browser console errors.
- Another app using the camera.
- You are opening the app on `localhost`.

### Windows dependency install fails

Most likely causes:

- Python version mismatch.
- Missing compatible wheels for ML packages.

Use Python 3.10/3.11 or WSL for the smoothest setup.

## Normal Workflow

1. Start the app.
2. Register each student with at least 5 face photos.
3. Adjust threshold if needed.
4. Upload an attendance photo or capture one camera frame.
5. Click `Mark attendance`.
6. Review present student IDs.

## Current Limitations

- Local prototype, not production hardened.
- No login or access control.
- No database.
- File storage only.
- Attendance is based on one image/frame in the simplified UI.
- Recognition quality depends heavily on image quality, face size, lighting, and threshold.

## Production Improvements

If this project is productionized, likely next steps are:

- Authentication and role-based access.
- Real database storage.
- Student management UI.
- Attendance history UI.
- Safer file upload validation.
- Deployment packaging.
- Better camera/session workflow.
- Model threshold calibration using real validation data.
