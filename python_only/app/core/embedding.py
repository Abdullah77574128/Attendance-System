import numpy as np
from app.config import EMBEDDING_DIM

def get_embedding(face) -> np.ndarray:
    """
    Extract 512-d embedding from a detected Face object.
    The embedding is already computed by InsightFace during detection.
    """
    # Face object has `embedding` attribute (normalised to unit length)
    emb = face.embedding
    if emb is None:
        raise ValueError("Face object does not contain embedding. Ensure recognition module is enabled.")
    # Ensure L2-normalized
    emb = emb.astype(np.float32)
    norm = np.linalg.norm(emb) + 1e-8
    return emb / norm

def embeddings_to_matrix(emb_list: list) -> np.ndarray:
    """Convert list of embeddings to a 2D numpy array (stack)."""
    return np.vstack(emb_list)
