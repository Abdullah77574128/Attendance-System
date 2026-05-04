# Face Attendance System Backend API

This folder contains the Python-only backend/API package.

It includes:

- `app/`: FastAPI backend, face detection, embedding, matching, and storage code
- `scripts/`: backend helper scripts
- `data/`: empty runtime data folders plus `matcher_settings.json`
- `requirements.txt`: Python dependencies
- `run.py`: backend startup entrypoint

It does not include the React frontend.

## Setup

Create and activate a Python environment:

```powershell
py -3.11 -m venv .venv-win
.\.venv-win\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run

```powershell
python run.py
```

Open API docs:

```text
http://localhost:8000/docs
```

## Main API Endpoints

- `POST /api/v1/register/student`
- `POST /api/v1/attendance/group`
- `GET /api/v1/matcher/settings`
- `PUT /api/v1/matcher/settings`
- `GET /api/v1/health`

The backend stores runtime data locally under `data/`.
