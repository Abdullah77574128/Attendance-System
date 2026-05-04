from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class StudentRegisterRequest(BaseModel):
    student_id: str
    student_name: Optional[str] = None
    # images are sent as multipart form, not in JSON

class StudentRegisterResponse(BaseModel):
    success: bool
    message: str
    student_id: str
    embeddings_saved: int
    failed_images: List[str] = []
    accepted_images: List[str] = []

class AttendanceRequest(BaseModel):
    # We'll accept images as multipart, but also allow frame paths? Better use multipart.
    # For simplicity, we'll define a model for response.
    pass

class AttendanceResponse(BaseModel):
    session_id: str
    present_students: List[str]
    frame_count: int
    timestamp: datetime

class StudentInfo(BaseModel):
    student_id: str
    student_name: Optional[str]
    embedding_count: int

class ThresholdTuneResponse(BaseModel):
    threshold: float
    margin: float
    roc_auc: float
    true_positive_rate: float
    false_positive_rate: float

class MatcherSettingsResponse(BaseModel):
    threshold: float
    margin: float

class MatcherSettingsUpdate(BaseModel):
    threshold: float = Field(..., ge=0.0, le=1.0)
    margin: float = Field(..., ge=0.0, le=1.0)
