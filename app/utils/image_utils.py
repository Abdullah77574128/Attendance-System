import cv2
import numpy as np

def load_image(path: str, resize: tuple = None) -> np.ndarray:
    """Load image from path, optionally resize, return BGR numpy array."""
    img = cv2.imread(path)
    if img is None:
        raise ValueError(f"Could not load image: {path}")
    if resize:
        img = cv2.resize(img, resize, interpolation=cv2.INTER_LINEAR)
    return img

def normalize_image(image: np.ndarray) -> np.ndarray:
    """
    Improve lighting consistency using CLAHE + mild gamma correction.
    Input/Output: BGR image.
    """
    # CLAHE on L channel in LAB
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l2 = clahe.apply(l)
    lab2 = cv2.merge((l2, a, b))
    img = cv2.cvtColor(lab2, cv2.COLOR_LAB2BGR)

    # Gamma correction (slight)
    gamma = 1.1
    inv = 1.0 / gamma
    table = (np.array([((i / 255.0) ** inv) * 255 for i in range(256)])).astype("uint8")
    img = cv2.LUT(img, table)
    return img

def augment_images(image: np.ndarray) -> list:
    """
    Generate a small set of augmented images for robust embeddings.
    Returns list of BGR images.
    """
    aug = [image]
    h, w = image.shape[:2]

    # Brightness/contrast variants
    for alpha, beta in [(1.1, 10), (0.9, -10)]:
        img = cv2.convertScaleAbs(image, alpha=alpha, beta=beta)
        aug.append(img)

    # Slight rotations
    for angle in (-8, 8):
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        img = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        aug.append(img)

    return aug

def compute_blurriness(face_crop: np.ndarray) -> float:
    """Return Laplacian variance (higher = sharper)."""
    gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
    return cv2.Laplacian(gray, cv2.CV_64F).var()

def crop_face(image: np.ndarray, bbox, margin: float = 0.2) -> np.ndarray:
    """Crop face with margin, return BGR array (for blur/quality checks)."""
    x1, y1, x2, y2 = map(int, bbox)
    h, w = y2 - y1, x2 - x1
    # add margin
    x1 = max(0, int(x1 - margin * w))
    y1 = max(0, int(y1 - margin * h))
    x2 = min(image.shape[1], int(x2 + margin * w))
    y2 = min(image.shape[0], int(y2 + margin * h))
    face = image[y1:y2, x1:x2]
    return face
