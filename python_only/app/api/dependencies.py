from fastapi import HTTPException
from app.core.matching import FaceMatcher
from app.config import DEFAULT_SIMILARITY_THRESHOLD, MATCHER_SETTINGS_PATH, TOP2_MARGIN
import json
import threading

# Global matcher instance (lazy loaded)
_matcher = None
_matcher_lock = threading.Lock()

def _default_matcher_settings() -> dict:
    return {
        "threshold": DEFAULT_SIMILARITY_THRESHOLD,
        "margin": TOP2_MARGIN,
    }

def _load_matcher_settings() -> dict:
    if not MATCHER_SETTINGS_PATH.exists():
        return _default_matcher_settings()

    try:
        with open(MATCHER_SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return _default_matcher_settings()

    defaults = _default_matcher_settings()
    return {
        "threshold": float(data.get("threshold", defaults["threshold"])),
        "margin": float(data.get("margin", defaults["margin"])),
    }

def _save_matcher_settings(settings: dict):
    MATCHER_SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MATCHER_SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)

def get_matcher(threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
                margin: float = TOP2_MARGIN) -> FaceMatcher:
    """Dependency to get or create the global matcher."""
    global _matcher
    if _matcher is None:
        with _matcher_lock:
            if _matcher is None:
                settings = _load_matcher_settings()
                _matcher = FaceMatcher(
                    threshold=settings["threshold"],
                    margin=settings["margin"]
                )
    return _matcher

def refresh_matcher():
    """Force reload of gallery (call after new registrations)."""
    global _matcher
    with _matcher_lock:
        if _matcher is not None:
            _matcher.refresh_gallery()

def get_matcher_settings() -> dict:
    matcher = get_matcher()
    return {
        "threshold": matcher.threshold,
        "margin": matcher.margin,
    }

def update_matcher_settings(threshold: float, margin: float) -> dict:
    matcher = get_matcher()
    with _matcher_lock:
        matcher.threshold = threshold
        matcher.margin = margin
        _save_matcher_settings({
            "threshold": matcher.threshold,
            "margin": matcher.margin,
        })
    return {
        "threshold": matcher.threshold,
        "margin": matcher.margin,
    }

# Optional: store attendance sessions in memory with expiration
from typing import Dict
from app.core.attendance import AttendanceSession
import time

# Simple in-memory store for active sessions (session_id -> (session, expiry))
_active_sessions: Dict[str, tuple] = {}
_SESSION_TIMEOUT = 3600  # 1 hour

def create_session(matcher: FaceMatcher) -> str:
    """Create a new attendance session and return its ID."""
    import uuid
    session_id = str(uuid.uuid4())
    session = AttendanceSession(matcher)
    _active_sessions[session_id] = (session, time.time() + _SESSION_TIMEOUT)
    return session_id

def get_session(session_id: str) -> AttendanceSession:
    """Retrieve session by ID, raise 404 if not found or expired."""
    if session_id not in _active_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    session, expiry = _active_sessions[session_id]
    if time.time() > expiry:
        del _active_sessions[session_id]
        raise HTTPException(status_code=404, detail="Session expired")
    return session

def cleanup_sessions():
    """Remove expired sessions (can be called periodically)."""
    now = time.time()
    expired = [sid for sid, (_, exp) in _active_sessions.items() if now > exp]
    for sid in expired:
        del _active_sessions[sid]
