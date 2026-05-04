import numpy as np
from app.config import MIN_DET_CONFIDENCE, MIN_FACE_SIZE, MIN_FACE_SIZE_GROUP, BLUR_THRESHOLD
from app.utils.image_utils import compute_blurriness, crop_face

def check_face_quality(face, image: np.ndarray, min_face_size: int = MIN_FACE_SIZE) -> tuple[bool, list]:
    """
    Check if a detected face meets quality standards.
    face: InsightFace Face object (with bbox, det_score).
    image: original BGR image (used to crop for blur check).
    """
    reasons = []
    # 1. Confidence
    if face.det_score < MIN_DET_CONFIDENCE:
        reasons.append(f"low_confidence<{MIN_DET_CONFIDENCE:.2f}")

    # 2. Face size
    bbox = face.bbox.astype(int)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    if w < min_face_size or h < min_face_size:
        reasons.append(f"small_face<{min_face_size}px")

    # 3. Blur (Laplacian variance on aligned crop)
    # Use face.landmark for alignment? For simplicity, crop raw bbox.
    # Better: use aligned face (InsightFace provides `face.normed_embedding` but we need crop)
    # We'll use crop_face with a small margin.
    crop = crop_face(image, bbox, margin=0.1)
    blur_val = compute_blurriness(crop)
    if blur_val < BLUR_THRESHOLD:
        reasons.append(f"blurry<{BLUR_THRESHOLD:.1f}")

    return (len(reasons) == 0), reasons

def is_face_quality(face, image: np.ndarray, min_face_size: int = MIN_FACE_SIZE) -> bool:
    ok, _ = check_face_quality(face, image, min_face_size=min_face_size)
    return ok
