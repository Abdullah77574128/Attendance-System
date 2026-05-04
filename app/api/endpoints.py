from fastapi import APIRouter, File, UploadFile, Form, Depends, HTTPException, BackgroundTasks
from typing import List, Optional
import shutil
import tempfile
from pathlib import Path
import numpy as np
from datetime import datetime

from app.models.schemas import (
    StudentRegisterResponse,
    AttendanceResponse, StudentInfo, ThresholdTuneResponse,
    MatcherSettingsResponse, MatcherSettingsUpdate
)
from app.api.dependencies import (
    get_matcher, refresh_matcher, create_session, get_session,
    get_matcher_settings, update_matcher_settings
)
from app.core.matching import FaceMatcher
from app.core.attendance import AttendanceSession
from app.core.detection import detect_faces
from app.core.quality import is_face_quality, check_face_quality
from app.core.embedding import get_embedding
from app.storage.embedding_repo import (
    save_student_embeddings, load_all_embeddings,
    load_student_embeddings
)
from app.config import (
    EMBEDDINGS_PER_STUDENT, FACE_DET_SIZE, REGISTERED_IMAGES_DIR,
    CLASS_IMAGES_DIR, ATTENDANCE_LOGS_DIR, REQUIRED_REAL_IMAGES, AUG_PER_IMAGE,
    MIN_FACE_SIZE_GROUP
)
from app.utils.image_utils import load_image, normalize_image, augment_images
from scripts.tune_threshold import load_validation_pairs, tune_threshold, tune_margin

router = APIRouter()

@router.post("/register/student", response_model=StudentRegisterResponse)
async def register_student(
    student_id: str = Form(...),
    student_name: Optional[str] = Form(None),
    images: List[UploadFile] = File(..., description="At least 5 images"),
    background_tasks: BackgroundTasks = None
):
    """Register a single student with multiple images."""
    if len(images) < REQUIRED_REAL_IMAGES:
        raise HTTPException(status_code=400,
                            detail=f"Need at least {REQUIRED_REAL_IMAGES} images, got {len(images)}")

    # Save images to temp
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_paths = []
        for i, img in enumerate(images):
            suffix = Path(img.filename).suffix
            tmp_file = Path(tmpdir) / f"{student_id}_{i}{suffix}"
            with open(tmp_file, "wb") as f:
                shutil.copyfileobj(img.file, f)
            tmp_paths.append(tmp_file)

        # Process images
        good_embeddings = []
        accepted = []
        failed = []
        failed_reasons = {}
        for img_path in tmp_paths:
            try:
                img = load_image(str(img_path), resize=FACE_DET_SIZE)
                # Normalize and augment for robust embeddings
                img = normalize_image(img)
                aug_list = augment_images(img)

                best_face = None
                best_conf = -1
                best_reasons = None
                best_conf_any = -1

                # Find a good face on the base image first
                faces = detect_faces(img)
                for face in faces:
                    ok, reasons = check_face_quality(face, img)
                    if face.det_score > best_conf_any:
                        best_conf_any = face.det_score
                        best_reasons = reasons
                    if ok and face.det_score > best_conf:
                        best_conf = face.det_score
                        best_face = face

                if best_face:
                    # Add embedding for base face
                    good_embeddings.append(get_embedding(best_face))
                    # Add embeddings for augmentations (up to limit)
                    for aug_img in aug_list[1:1 + AUG_PER_IMAGE]:
                        if len(good_embeddings) >= EMBEDDINGS_PER_STUDENT:
                            break
                        faces_aug = detect_faces(aug_img)
                        if faces_aug:
                            good_embeddings.append(get_embedding(faces_aug[0]))

                    accepted.append(img_path.name)
                    # Save a copy permanently
                    student_dir = REGISTERED_IMAGES_DIR / student_id
                    student_dir.mkdir(exist_ok=True)
                    shutil.copy2(img_path, student_dir / f"{len(accepted)}.jpg")
                else:
                    failed.append(img_path.name)
                    if faces:
                        failed_reasons[img_path.name] = best_reasons or ["no_good_face"]
                    else:
                        failed_reasons[img_path.name] = ["no_face_detected"]
            except Exception as e:
                failed.append(f"{img_path.name} (error: {e})")
                failed_reasons[img_path.name] = [f"error:{e}"]

            if len(good_embeddings) >= EMBEDDINGS_PER_STUDENT:
                break

        if len(good_embeddings) < EMBEDDINGS_PER_STUDENT:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": f"Only got {len(good_embeddings)} good embeddings.",
                    "accepted_images": accepted,
                    "failed_images": failed,
                    "failed_reasons": failed_reasons
                }
            )

        # Save embeddings (with mean)
        save_student_embeddings(student_id, good_embeddings[:EMBEDDINGS_PER_STUDENT])

        # Save metadata if name provided
        if student_name:
            meta_path = REGISTERED_IMAGES_DIR / student_id / "metadata.txt"
            with open(meta_path, "w") as f:
                f.write(f"ID: {student_id}\nName: {student_name}\n")

    # Refresh matcher in background
    if background_tasks:
        background_tasks.add_task(refresh_matcher)

    return StudentRegisterResponse(
        success=True,
        message=f"Student {student_id} registered",
        student_id=student_id,
        embeddings_saved=len(good_embeddings),
        failed_images=failed,
        accepted_images=accepted
    )

@router.post("/attendance/start", response_model=dict)
async def start_attendance_session(matcher: FaceMatcher = Depends(get_matcher)):
    """Start a new attendance session and return session ID."""
    session_id = create_session(matcher)
    return {"session_id": session_id}

@router.post("/attendance/{session_id}/frame")
async def process_frame(
    session_id: str,
    file: UploadFile = File(...),
    session: AttendanceSession = Depends(get_session)
):
    """Upload a single frame for processing in an existing session."""
    # Load image
    contents = await file.read()
    import cv2
    import numpy as np
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Invalid image")

    # Process frame
    ids = session.process_frame(img)
    return {"frame_recognized": ids}

@router.post("/attendance/debug")
async def debug_single_image(
    file: UploadFile = File(...),
    matcher: FaceMatcher = Depends(get_matcher)
):
    """
    Debug endpoint: returns similarity scores for the best match per detected face.
    """
    contents = await file.read()
    import cv2
    import numpy as np
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Invalid image")

    faces = detect_faces(img)
    results = []
    for face in faces:
        ok, reasons = check_face_quality(face, img)
        emb = get_embedding(face)
        score = matcher.score(emb)
        results.append({
            "det_score": float(face.det_score),
            "quality_ok": ok,
            "quality_reasons": reasons,
            "match_score": score,
        })
    return {"faces": results, "face_count": len(faces)}

@router.post("/attendance/{session_id}/finish", response_model=AttendanceResponse)
async def finish_attendance(session_id: str, session: AttendanceSession = Depends(get_session)):
    """Finish session and return attendance list."""
    present = session.get_attendance()
    # Optionally store result in DB
    return AttendanceResponse(
        session_id=session_id,
        present_students=present,
        frame_count=len(session.frame_results),
        timestamp=datetime.now()
    )

@router.post("/attendance/group")
async def attendance_from_group_image(
    file: UploadFile = File(...),
    class_id: Optional[str] = Form(None),
    note: Optional[str] = Form(None),
    matcher: FaceMatcher = Depends(get_matcher)
):
    """
    Upload a single classroom image, store it locally, and return present students.
    This does NOT use majority voting; it's a single-frame inference.
    """
    contents = await file.read()
    import cv2
    import numpy as np
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Invalid image")

    # Detect + match in a single frame
    faces = detect_faces(img)
    image_height, image_width = img.shape[:2]
    recognized = []
    detections = []
    for face in faces:
        bbox = face.bbox.astype(int)
        quality_ok = is_face_quality(face, img, min_face_size=MIN_FACE_SIZE_GROUP)
        student_id = None
        label = "Unknown"
        color = (0, 200, 255)

        if quality_ok:
            emb = get_embedding(face)
            student_id = matcher.match(emb)
            if student_id:
                recognized.append(student_id)
                label = student_id
                color = (0, 255, 0)
        else:
            label = "Ignored"
            color = (255, 191, 0)

        detections.append({
            "title": label,
            "matched": bool(student_id),
            "quality_ok": quality_ok,
            "bbox": {
                "x": int(bbox[0]),
                "y": int(bbox[1]),
                "width": int(max(0, bbox[2] - bbox[0])),
                "height": int(max(0, bbox[3] - bbox[1])),
            },
            "bbox_normalized": {
                "x": float(bbox[0] / image_width),
                "y": float(bbox[1] / image_height),
                "width": float(max(0, bbox[2] - bbox[0]) / image_width),
                "height": float(max(0, bbox[3] - bbox[1]) / image_height),
            },
        })

        import cv2
        cv2.rectangle(img, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)
        cv2.putText(img, label, (bbox[0], max(0, bbox[1]-10)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    recognized = sorted(list(set(recognized)))

    # Store image
    import uuid
    ts = datetime.now()
    day_dir = CLASS_IMAGES_DIR / ts.strftime("%Y%m%d")
    day_dir.mkdir(parents=True, exist_ok=True)
    img_id = str(uuid.uuid4())
    ext = Path(file.filename).suffix or ".jpg"
    image_path = day_dir / f"{ts.strftime('%H%M%S')}_{img_id}{ext}"
    # Save original image
    with open(image_path, "wb") as f:
        f.write(contents)

    # Save annotated image
    annotated_path = day_dir / f"{ts.strftime('%H%M%S')}_{img_id}_annotated{ext}"
    import cv2
    cv2.imwrite(str(annotated_path), img)

    # Store attendance log (JSON)
    log = {
        "timestamp": ts.isoformat(),
        "class_id": class_id,
        "note": note,
        "image_path": str(image_path),
        "annotated_image_path": str(annotated_path),
        "present_students": recognized,
        "face_count": len(faces),
    }
    log_path = ATTENDANCE_LOGS_DIR / f"{ts.strftime('%Y%m%d_%H%M%S')}_{img_id}.json"
    import json
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log, f, indent=2)

    return {
        "present_students": recognized,
        "detections": detections,
        "image_width": image_width,
        "image_height": image_height,
        "image_path": str(image_path),
        "annotated_image_path": str(annotated_path),
        "log_path": str(log_path),
        "face_count": len(faces),
        "timestamp": ts.isoformat(),
    }

@router.get("/students", response_model=List[StudentInfo])
async def list_students():
    """List all registered students with metadata."""
    embeddings_dict = load_all_embeddings()
    result = []
    for student_id, emb_array in embeddings_dict.items():
        name = None
        meta_path = REGISTERED_IMAGES_DIR / student_id / "metadata.txt"
        if meta_path.exists():
            with open(meta_path) as f:
                lines = f.readlines()
                if len(lines) > 1:
                    name = lines[1].split(":")[1].strip()
        result.append(StudentInfo(
            student_id=student_id,
            student_name=name,
            embedding_count=emb_array.shape[0]
        ))
    return result

@router.post("/tune", response_model=ThresholdTuneResponse)
async def tune_threshold_endpoint():
    """Run threshold tuning on validation set and return optimal values."""
    try:
        pos_sims, neg_sims = load_validation_pairs()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation data error: {e}")

    if len(pos_sims) == 0 or len(neg_sims) == 0:
        raise HTTPException(status_code=400, detail="Insufficient validation data")

    # Compute ROC and get best threshold
    from sklearn.metrics import roc_curve, auc
    import numpy as np

    y_true = np.concatenate([np.ones_like(pos_sims), np.zeros_like(neg_sims)])
    y_score = np.concatenate([pos_sims, neg_sims])

    fpr, tpr, thresholds = roc_curve(y_true, y_score)
    roc_auc = auc(fpr, tpr)
    youden = tpr - fpr
    best_idx = np.argmax(youden)
    best_thresh = thresholds[best_idx]
    best_tpr = tpr[best_idx]
    best_fpr = fpr[best_idx]

    # Tune margin using percentile method
    margins = []
    for pos in pos_sims:
        neg = np.random.choice(neg_sims)
        margins.append(pos - neg)
    recommended_margin = float(np.percentile(margins, 10))

    return ThresholdTuneResponse(
        threshold=float(best_thresh),
        margin=recommended_margin,
        roc_auc=float(roc_auc),
        true_positive_rate=float(best_tpr),
        false_positive_rate=float(best_fpr)
    )

@router.post("/matcher/reload")
async def reload_matcher(background_tasks: BackgroundTasks):
    """Force reload of gallery embeddings (after manual changes)."""
    background_tasks.add_task(refresh_matcher)
    return {"message": "Matcher reload scheduled"}

@router.get("/matcher/settings", response_model=MatcherSettingsResponse)
async def read_matcher_settings():
    return MatcherSettingsResponse(**get_matcher_settings())

@router.put("/matcher/settings", response_model=MatcherSettingsResponse)
async def write_matcher_settings(payload: MatcherSettingsUpdate):
    return MatcherSettingsResponse(**update_matcher_settings(
        threshold=payload.threshold,
        margin=payload.margin
    ))

@router.get("/health")
async def health():
    return {"status": "ok"}
