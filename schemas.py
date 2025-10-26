# app/schemas.py
# ---
# - تعريف نماذج Pydantic للتحقق من صحة البيانات (validation) وتسلسلها (serialization).
# - Schemas للإدخال (Create/Update) والإخراج (Read) لضمان API type-safe.

from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Dict, Any
from .models import UserRole
import datetime

# --- Token Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# --- User Schemas ---
class UserBase(BaseModel):
    email: EmailStr
    role: UserRole = UserRole.teacher

class UserCreate(UserBase):
    password: str

class UserInDB(UserBase):
    id: int
    
    class Config:
        from_attributes = True

# --- Subject Schemas ---
class SubjectBase(BaseModel):
    name: str

class SubjectCreate(SubjectBase):
    pass

class Subject(SubjectBase):
    id: int
    
    class Config:
        from_attributes = True

# --- Student and Result Schemas ---
class ResultDetails(BaseModel):
    id: int
    subject: Subject
    details: Dict[str, Any]
    total: int
    
    class Config:
        from_attributes = True

class StudentPublic(BaseModel):
    id: str
    name: str
    results: List[ResultDetails] = []

    class Config:
        from_attributes = True
        
# --- Upload Schemas ---
class UploadSummary(BaseModel):
    added: int
    updated: int
    errors: List[str]
    
# --- Report Schemas ---
class SubjectStats(BaseModel):
    subject_id: int
    subject_name: str
    average: float
    max_score: float
    min_score: float
    distribution: Dict[str, int] # e.g., {"A": 10, "B": 25, ...}