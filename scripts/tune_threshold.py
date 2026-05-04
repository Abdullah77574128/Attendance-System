#!/usr/bin/env python3
"""
Tune similarity threshold and margin using ROC curve on a validation set.

Validation set structure:
    data/validation_set/
        positive/    # pairs of same identity (or images of same person)
        negative/    # pairs of different identities

For simplicity, we assume the validation set contains cropped aligned faces.
Alternatively, we can use a directory of images with known labels and generate pairs.
"""

import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve, auc
from itertools import combinations
import random

sys.path.append(str(Path(__file__).parent.parent))

from app.core.embedding import get_embedding
from app.core.detection import detect_faces
from app.utils.image_utils import load_image
from app.config import VALIDATION_DIR

def load_validation_pairs():
    """
    Load validation images and create positive/negative pairs.
    Assumes each identity has its own folder under validation_set/.
    Example:
        validation_set/
            person1/
                img1.jpg, img2.jpg
            person2/
                img1.jpg, img2.jpg
    """
    pos_sims = []
    neg_sims = []

    # Get all identity folders
    identities = [d for d in VALIDATION_DIR.iterdir() if d.is_dir()]

    # For each identity, generate positive pairs (same person)
    for ident in identities:
        images = list(ident.glob("*.jpg")) + list(ident.glob("*.png"))
        if len(images) < 2:
            continue
        # Get embeddings for all images of this person
        embs = []
        for img_path in images:
            img = load_image(str(img_path))
            faces = detect_faces(img)
            if faces:
                # Use first face (assuming single face per image)
                embs.append(get_embedding(faces[0]))
        # All pairwise combinations
        for (e1, e2) in combinations(embs, 2):
            sim = np.dot(e1, e2)
            pos_sims.append(sim)

    # Generate negative pairs (different persons)
    # We'll randomly pick two different identities and one image from each
    all_embs_by_id = []
    for ident in identities:
        images = list(ident.glob("*.jpg")) + list(ident.glob("*.png"))
        if not images:
            continue
        # Pick a random image from this identity
        img_path = random.choice(images)
        img = load_image(str(img_path))
        faces = detect_faces(img)
        if faces:
            all_embs_by_id.append(get_embedding(faces[0]))

    # Create negative pairs
    for i in range(len(all_embs_by_id)):
        for j in range(i+1, len(all_embs_by_id)):
            sim = np.dot(all_embs_by_id[i], all_embs_by_id[j])
            neg_sims.append(sim)

    return np.array(pos_sims), np.array(neg_sims)

def tune_threshold(pos_sims, neg_sims):
    """Compute ROC and find best threshold using Youden's index."""
    y_true = np.concatenate([np.ones_like(pos_sims), np.zeros_like(neg_sims)])
    y_score = np.concatenate([pos_sims, neg_sims])

    fpr, tpr, thresholds = roc_curve(y_true, y_score)
    roc_auc = auc(fpr, tpr)

    # Youden's index = tpr - fpr
    youden = tpr - fpr
    best_idx = np.argmax(youden)
    best_thresh = thresholds[best_idx]
    best_tpr = tpr[best_idx]
    best_fpr = fpr[best_idx]

    print(f"ROC AUC: {roc_auc:.3f}")
    print(f"Best threshold: {best_thresh:.3f} (TPR={best_tpr:.3f}, FPR={best_fpr:.3f})")

    # Plot ROC
    plt.figure()
    plt.plot(fpr, tpr, label=f'ROC (AUC = {roc_auc:.2f})')
    plt.plot([0, 1], [0, 1], 'k--')
    plt.scatter(best_fpr, best_tpr, c='red', label=f'Best threshold = {best_thresh:.2f}')
    plt.xlabel('False Positive Rate')
    plt.ylabel('True Positive Rate')
    plt.title('ROC Curve for Face Similarity')
    plt.legend()
    plt.savefig('roc_curve.png')
    print("ROC curve saved as roc_curve.png")

    return best_thresh

def tune_margin(pos_sims, neg_sims, threshold):
    """
    Find optimal margin by evaluating on positive pairs.
    For each positive pair, we need a "second best" similarity from a different identity.
    This is more complex; a simple approach: assume we have a gallery and compute
    the gap between best (positive) and second best (negative) for each probe.
    Here we'll simulate by pairing each positive similarity with a random negative.
    """
    # Simulate top-2 scores: best = pos_sim, second = random negative
    margins = []
    for pos in pos_sims:
        # pick a random negative similarity
        neg = np.random.choice(neg_sims)
        margins.append(pos - neg)

    # We want a margin that keeps most positive pairs above it
    # Choose margin such that, say, 95% of positive margins are above it
    margin_candidates = np.percentile(margins, [5, 10, 15, 20])
    print(f"Suggested margins (5th,10th,15th,20th percentiles): {margin_candidates}")
    # A conservative choice: 10th percentile
    recommended_margin = np.percentile(margins, 10)
    print(f"Recommended margin (10th percentile): {recommended_margin:.3f}")
    return recommended_margin

if __name__ == "__main__":
    print("Loading validation pairs...")
    pos_sims, neg_sims = load_validation_pairs()
    print(f"Positive pairs: {len(pos_sims)}, Negative pairs: {len(neg_sims)}")

    if len(pos_sims) == 0 or len(neg_sims) == 0:
        print("Error: Not enough validation data.")
        sys.exit(1)

    best_thresh = tune_threshold(pos_sims, neg_sims)
    best_margin = tune_margin(pos_sims, neg_sims, best_thresh)

    print("\nRecommended settings:")
    print(f"  threshold = {best_thresh:.3f}")
    print(f"  margin = {best_margin:.3f}")

    # Optionally update config file (manual for now)