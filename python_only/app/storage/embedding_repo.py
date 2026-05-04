import numpy as np
from pathlib import Path
from typing import Dict, List
from app.config import EMBEDDINGS_DIR, EMBEDDINGS_PER_STUDENT

def save_student_embeddings(student_id: str, embeddings: List[np.ndarray]):
    """
    Save exactly EMBEDDINGS_PER_STUDENT embeddings for a student.
    Overwrites any existing data.
    """
    if len(embeddings) != EMBEDDINGS_PER_STUDENT:
        raise ValueError(f"Expected {EMBEDDINGS_PER_STUDENT} embeddings, got {len(embeddings)}")
    # Stack into a (K, 512) array
    emb_array = np.vstack(embeddings)
    # Normalize each embedding to unit length
    norms = np.linalg.norm(emb_array, axis=1, keepdims=True) + 1e-8
    emb_array = emb_array / norms
    # Save mean embedding for stability
    mean_emb = emb_array.mean(axis=0, keepdims=True).astype(np.float32)
    # Normalize mean embedding to unit length
    mean_emb /= np.linalg.norm(mean_emb) + 1e-8
    emb_array = np.vstack([emb_array, mean_emb])
    file_path = EMBEDDINGS_DIR / f"{student_id}.npy"
    np.save(file_path, emb_array)
    print(f"Saved {student_id} embeddings to {file_path}")

def load_student_embeddings(student_id: str) -> np.ndarray:
    """Return (5,512) array for the student."""
    file_path = EMBEDDINGS_DIR / f"{student_id}.npy"
    if not file_path.exists():
        raise FileNotFoundError(f"No embeddings found for {student_id}")
    return np.load(file_path)

def load_all_embeddings() -> Dict[str, np.ndarray]:
    """Load all student embeddings into a dict {student_id: (5,512) array}."""
    embeddings = {}
    for npy_file in EMBEDDINGS_DIR.glob("*.npy"):
        student_id = npy_file.stem
        embeddings[student_id] = np.load(npy_file)
    return embeddings
