#!/usr/bin/env python3
"""
CLI script to register a new student.
Usage: python register_student.py --id STUDENT_ID --images IMG1 IMG2 ... IMG5
"""
import argparse
import sys
from pathlib import Path
import cv2
import numpy as np
from tqdm import tqdm

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from app.config import REQUIRED_REAL_IMAGES, EMBEDDINGS_PER_STUDENT, AUG_PER_IMAGE, FACE_DET_SIZE
from app.utils.image_utils import load_image, normalize_image, augment_images
from app.core.detection import detect_faces
from app.core.quality import is_face_quality
from app.core.embedding import get_embedding
from app.storage.embedding_repo import save_student_embeddings

def register_student(student_id: str, image_paths: list):
    """Collect embeddings from provided images (with augmentation)."""
    embeddings = []
    for img_path in tqdm(image_paths, desc="Processing images"):
        # Load image (resize for faster detection)
        img = load_image(str(img_path), resize=FACE_DET_SIZE)
        img = normalize_image(img)
        aug_list = augment_images(img)
        faces = detect_faces(img)

        # Try to get one good face per image (prefer highest confidence)
        best_face = None
        best_conf = -1
        for face in faces:
            if is_face_quality(face, img):
                if face.det_score > best_conf:
                    best_conf = face.det_score
                    best_face = face

        if best_face is not None:
            embeddings.append(get_embedding(best_face))
            for aug_img in aug_list[1:1 + AUG_PER_IMAGE]:
                if len(embeddings) >= EMBEDDINGS_PER_STUDENT:
                    break
                faces_aug = detect_faces(aug_img)
                if faces_aug:
                    embeddings.append(get_embedding(faces_aug[0]))
            if len(embeddings) >= EMBEDDINGS_PER_STUDENT:
                break
        else:
            print(f"Warning: No good face found in {img_path}")

    if len(embeddings) < EMBEDDINGS_PER_STUDENT:
        print(f"Error: Only got {len(embeddings)} good embeddings, need {EMBEDDINGS_PER_STUDENT}.")
        sys.exit(1)

    save_student_embeddings(student_id, embeddings)
    print(f"Successfully registered {student_id} with {len(embeddings)} embeddings.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Register a student with 5 face images.")
    parser.add_argument("--id", required=True, help="Student ID (e.g., 'S001')")
    parser.add_argument("--images", nargs="+", required=True,
                        help="Paths to at least 5 face images (more will be processed until 5 good ones found)")
    args = parser.parse_args()

    if len(args.images) < REQUIRED_REAL_IMAGES:
        print(f"Error: Need at least {REQUIRED_REAL_IMAGES} images.")
        sys.exit(1)

    register_student(args.id, args.images)
