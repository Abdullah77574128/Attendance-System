import insightface
import numpy as np
from app.config import INSIGHTFACE_MODEL, INSIGHTFACE_PROVIDERS, FACE_DET_SIZE
from app.utils.image_utils import load_image, normalize_image

# Global FaceAnalysis instance (load once)
_face_analyzer = None

def get_face_analyzer():
    """Lazy initialisation of InsightFace FaceAnalysis (RetinaFace + ArcFace)."""
    global _face_analyzer
    if _face_analyzer is None:
        _face_analyzer = insightface.app.FaceAnalysis(
            name=INSIGHTFACE_MODEL,
            providers=INSIGHTFACE_PROVIDERS,
            allowed_modules=['detection', 'recognition']  # we need both
        )
        # Prepare the model (download if needed)
        _face_analyzer.prepare(ctx_id=-1, det_size=FACE_DET_SIZE)  # -1 forces CPU, 0 for GPU
    return _face_analyzer

def detect_faces(image: np.ndarray) -> list:
    """
    Detect faces in image using RetinaFace.
    Returns list of Face objects (each contains bbox, landmarks, confidence, embedding).
    Note: image must be BGR (as loaded by cv2).
    """
    analyzer = get_face_analyzer()
    # Normalize lighting before detection for robustness
    image_n = normalize_image(image)
    # InsightFace expects RGB, but FaceAnalysis handles BGR internally.
    faces = analyzer.get(image_n)
    return faces
