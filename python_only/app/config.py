import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
EMBEDDINGS_DIR = DATA_DIR / "embeddings"
VALIDATION_DIR = DATA_DIR / "validation_set"
REGISTERED_IMAGES_DIR = DATA_DIR / "registered"
CLASS_IMAGES_DIR = DATA_DIR / "class_images"
ATTENDANCE_LOGS_DIR = DATA_DIR / "attendance_logs"
MATCHER_SETTINGS_PATH = DATA_DIR / "matcher_settings.json"

# Ensure directories exist
EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)
VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
REGISTERED_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
CLASS_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
ATTENDANCE_LOGS_DIR.mkdir(parents=True, exist_ok=True)

# InsightFace settings
INSIGHTFACE_MODEL = "buffalo_l"          # good CPU performance
INSIGHTFACE_PROVIDERS = ["CPUExecutionProvider"]  # force CPU
FACE_DET_SIZE = (640, 480)                # resize images to this for detection speed
MIN_DET_CONFIDENCE = 0.5                   # RetinaFace confidence threshold (loosened for angles)
MIN_FACE_SIZE = 50                          # minimum face side length (pixels)
BLUR_THRESHOLD = 40.0                        # lower = stricter (Laplacian variance)
MIN_FACE_SIZE_GROUP = 35                    # lower threshold for group images

# Embedding settings
EMBEDDING_DIM = 512
EMBEDDINGS_PER_STUDENT = 15

# Registration quality
REQUIRED_REAL_IMAGES = 5                    # must provide at least 5 real images
AUG_PER_IMAGE = 3                           # number of augmentations per real image

# Matching settings
DEFAULT_SIMILARITY_THRESHOLD = 0.50   # strict threshold to reduce false matches
TOP2_MARGIN = 0.10                    # minimum gap between best and second best

# Auto-tuning (data-driven) for best threshold/margin
AUTO_TUNE_THRESHOLD = False
AUTO_TUNE_MIN_STUDENTS = 2
AUTO_TUNE_MIN_POS = 3
AUTO_TUNE_NEG_SAMPLES = 1000
AUTO_TUNE_MARGIN_PERCENTILE = 10

# Attendance settings
MIN_VOTES_PER_STUDENT = 3              # majority voting threshold (e.g., 3 out of 5 frames)
SESSION_TIMEOUT = 300                   # seconds before a new session can mark same student again (optional)
