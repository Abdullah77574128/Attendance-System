import numpy as np
from typing import Optional
from app.config import (
    DEFAULT_SIMILARITY_THRESHOLD, TOP2_MARGIN,
    AUTO_TUNE_THRESHOLD, AUTO_TUNE_MIN_STUDENTS,
    AUTO_TUNE_MIN_POS, AUTO_TUNE_NEG_SAMPLES,
    AUTO_TUNE_MARGIN_PERCENTILE
)
from app.storage.embedding_repo import load_all_embeddings

class FaceMatcher:
    """
    Efficient matcher using pre‑loaded gallery of embeddings.
    All embeddings are L2‑normalised (already done by InsightFace).
    """
    def __init__(self, threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
                 margin: float = TOP2_MARGIN):
        self.threshold = threshold
        self.margin = margin
        self._gallery_embeddings = None   # 2D array (N_students*5, 512)
        self._student_ids = None           # list of student IDs, repeated per embedding
        self._student_to_indices = None     # for mapping back (optional)
        self.load_gallery()

    def load_gallery(self):
        """Load all student embeddings and build a flat gallery matrix."""
        student_data = load_all_embeddings()  # Dict[str, np.ndarray] each (5,512)
        if not student_data:
            self._gallery_embeddings = np.empty((0, 512), dtype=np.float32)
            self._student_ids = []
            return

        embeddings_list = []
        ids_list = []
        for student_id, emb_array in student_data.items():
            # emb_array shape (K, 512) incl. mean embedding
            embeddings_list.append(emb_array)
            ids_list.extend([student_id] * emb_array.shape[0])

        self._gallery_embeddings = np.vstack(embeddings_list).astype(np.float32)  # (N, 512)
        # Ensure gallery is normalized
        norms = np.linalg.norm(self._gallery_embeddings, axis=1, keepdims=True) + 1e-8
        self._gallery_embeddings = self._gallery_embeddings / norms
        self._student_ids = ids_list
        if AUTO_TUNE_THRESHOLD:
            self.auto_tune_threshold()

    def match(self, query_embedding: np.ndarray) -> Optional[str]:
        """
        Return student ID if a good match is found, else None.
        Uses cosine similarity (dot product on normalized vectors).
        """
        if self._gallery_embeddings.shape[0] == 0:
            return None

        # Compute cosine similarities
        q = query_embedding.astype(np.float32)
        q = q / (np.linalg.norm(q) + 1e-8)
        sims = np.dot(self._gallery_embeddings, q)  # (N,)

        # Get top two scores and their indices
        if len(sims) < 2:
            # Only one gallery embedding? then just check threshold
            best_idx = 0
            best_score = sims[0]
            second_score = -1.0
        else:
            # Use argpartition for efficiency (O(N) instead of full sort)
            # Get indices of top 2
            top2_indices = np.argpartition(sims, -2)[-2:]
            top2_scores = sims[top2_indices]
            # Sort descending
            sorted_idx = np.argsort(top2_scores)[::-1]
            best_idx = top2_indices[sorted_idx[0]]
            best_score = top2_scores[sorted_idx[0]]
            second_score = top2_scores[sorted_idx[1]]

        # Apply rules
        if best_score < self.threshold:
            return None

        # Only apply margin if second-best is a different student
        if len(sims) >= 2:
            best_id = self._student_ids[best_idx]
            second_id = self._student_ids[top2_indices[sorted_idx[1]]]
            if best_id != second_id and (best_score - second_score) < self.margin:
                return None

        # Return student ID corresponding to best match
        return self._student_ids[best_idx]

    def score(self, query_embedding: np.ndarray) -> Optional[dict]:
        """
        Return best/second-best scores and IDs without applying thresholds.
        Useful for debugging.
        """
        if self._gallery_embeddings.shape[0] == 0:
            return None

        q = query_embedding.astype(np.float32)
        q = q / (np.linalg.norm(q) + 1e-8)
        similarities = np.dot(self._gallery_embeddings, q)
        if len(similarities) == 0:
            return None

        if len(similarities) < 2:
            best_idx = 0
            best_score = float(similarities[0])
            second_idx = None
            second_score = None
        else:
            top2_indices = np.argpartition(similarities, -2)[-2:]
            top2_scores = similarities[top2_indices]
            sorted_idx = np.argsort(top2_scores)[::-1]
            best_idx = top2_indices[sorted_idx[0]]
            second_idx = top2_indices[sorted_idx[1]]
            best_score = float(top2_scores[sorted_idx[0]])
            second_score = float(top2_scores[sorted_idx[1]])

        return {
            "best_id": self._student_ids[best_idx],
            "best_score": best_score,
            "second_id": self._student_ids[second_idx] if second_idx is not None else None,
            "second_score": second_score,
            "threshold": self.threshold,
            "margin": self.margin,
        }

    def update_threshold(self, new_threshold: float):
        self.threshold = new_threshold

    def refresh_gallery(self):
        """Call after new registrations to reload embeddings."""
        self.load_gallery()

    def auto_tune_threshold(self):
        """
        Auto-tune threshold and margin from current gallery embeddings.
        Uses intra-student similarities as positives and inter-student similarities as negatives.
        """
        # Build per-student embedding lists
        student_data = load_all_embeddings()
        if len(student_data) < AUTO_TUNE_MIN_STUDENTS:
            return

        # Positive sims: within each student (exclude mean row if present)
        pos_sims = []
        for emb_array in student_data.values():
            if emb_array.shape[0] < 2:
                continue
            sims = emb_array @ emb_array.T  # (k, k)
            k = sims.shape[0]
            triu = np.triu_indices(k, k=1)
            pos = sims[triu]
            pos_sims.extend(pos.tolist())

        if len(pos_sims) < AUTO_TUNE_MIN_POS:
            return

        # Negatives: random pairs from different students
        all_embs = []
        all_ids = []
        for sid, emb_array in student_data.items():
            all_embs.append(emb_array)
            all_ids.extend([sid] * emb_array.shape[0])
        all_embs = np.vstack(all_embs)
        all_ids = np.array(all_ids)

        neg_sims = []
        n = all_embs.shape[0]
        rng = np.random.default_rng(42)
        max_samples = min(AUTO_TUNE_NEG_SAMPLES, n * (n - 1) // 2)
        tries = 0
        while len(neg_sims) < max_samples and tries < max_samples * 5:
            i = rng.integers(0, n)
            j = rng.integers(0, n)
            if i == j:
                tries += 1
                continue
            if all_ids[i] == all_ids[j]:
                tries += 1
                continue
            neg_sims.append(float(np.dot(all_embs[i], all_embs[j])))
            tries += 1

        if len(neg_sims) == 0:
            return

        # Compute best threshold using Youden's index
        try:
            from sklearn.metrics import roc_curve
            y_true = np.concatenate([np.ones(len(pos_sims)), np.zeros(len(neg_sims))])
            y_score = np.concatenate([np.array(pos_sims), np.array(neg_sims)])
            fpr, tpr, thresholds = roc_curve(y_true, y_score)
            youden = tpr - fpr
            best_idx = int(np.argmax(youden))
            self.threshold = float(thresholds[best_idx])
        except Exception:
            # If sklearn is not available, keep existing threshold
            return

        # Tune margin using percentile of (pos - neg)
        diffs = []
        for pos in pos_sims:
            neg = neg_sims[rng.integers(0, len(neg_sims))]
            diffs.append(pos - neg)
        if diffs:
            self.margin = float(np.percentile(diffs, AUTO_TUNE_MARGIN_PERCENTILE))
