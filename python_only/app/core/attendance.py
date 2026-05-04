import numpy as np
from collections import Counter
from typing import List, Optional, Set
from app.config import MIN_VOTES_PER_STUDENT
from app.core.matching import FaceMatcher
from app.core.detection import detect_faces
from app.core.quality import is_face_quality
from app.core.embedding import get_embedding

class AttendanceSession:
    """
    Process a sequence of classroom images and determine which students are present.
    Prevents duplicate marking within the same session.
    """
    def __init__(self, matcher: FaceMatcher, min_votes: int = MIN_VOTES_PER_STUDENT):
        self.matcher = matcher
        self.min_votes = min_votes
        self.frame_results = []          # list of sets: student IDs recognised in each frame
        self.already_marked: Set[str] = set()   # students already counted in this session

    def process_frame(self, image: np.ndarray) -> List[str]:
        """
        Process a single frame: detect faces, filter quality, match each, return list of IDs.
        """
        faces = detect_faces(image)
        frame_ids = []
        for face in faces:
            if not is_face_quality(face, image):
                continue
            emb = get_embedding(face)
            student_id = self.matcher.match(emb)
            if student_id:
                frame_ids.append(student_id)
        # Remove duplicates within the same frame (if multiple faces of same student)
        frame_ids = list(set(frame_ids))
        self.frame_results.append(set(frame_ids))
        return frame_ids

    def get_attendance(self) -> List[str]:
        """
        After processing all frames, perform majority voting and return present students.
        """
        if not self.frame_results:
            return []

        # Count votes across frames
        vote_counter = Counter()
        for frame_set in self.frame_results:
            vote_counter.update(frame_set)

        # Determine present students based on min_votes
        present = [sid for sid, count in vote_counter.items()
                   if count >= self.min_votes and sid not in self.already_marked]

        # Update already_marked to prevent re-marking in same session
        self.already_marked.update(present)
        return present

    def reset(self):
        """Clear session data for a new session."""
        self.frame_results = []
        # Keep already_marked? Usually we want a fresh session, so reset both.
        self.already_marked = set()

    def process_images(self, images: List[np.ndarray]) -> List[str]:
        """
        Convenience method: process list of images and return attendance.
        """
        for img in images:
            self.process_frame(img)
        return self.get_attendance()