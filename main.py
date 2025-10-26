# app/main.py
# ---
# - نقطة الدخول الرئيسية لتطبيق FastAPI.
# - يجمع الـ Routers المختلفة من أجزاء التطبيق.
# - يهيئ الـ Rate Limiter البسيط للبحث عن الطلاب.
# - يطبق إعدادات مثل CORS إذا لزم الأمر (غير مضافة هنا للاختصار).

import time
from datetime import timedelta
from typing import List, Dict, Any

from fastapi import Depends, FastAPI, HTTPException, status, Form, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from . import auth, crud, models, schemas
from .db import engine
from .deps import get_db, require_admin, require_teacher
from .parse_excel import parse_student_results

# Create all tables (Alembic is the preferred way for production)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Student Results API")

# Simple in-memory rate limiting
RATE_LIMIT_DURATION = timedelta(minutes=1)
RATE_LIMIT_REQUESTS = 10
request_counts: Dict[str, List[float]] = {}


def rate_limiter(ip: str):
    now = time.time()
    if ip not in request_counts:
        request_counts[ip] = []
    
    # Remove old timestamps
    request_counts[ip] = [t for t in request_counts[ip] if now - t < RATE_LIMIT_DURATION.total_seconds()]
    
    if len(request_counts[ip]) >= RATE_LIMIT_REQUESTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later."
        )
    request_counts[ip].append(now)

# --- Authentication Endpoints ---
@app.post("/auth/token", response_model=schemas.Token)
def login_for_access_token(
    db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()
):
    user = crud.get_user_by_email(db, email=form_data.username)
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/auth/register", response_model=schemas.UserInDB, status_code=status.HTTP_201_CREATED)
def register_user(
    user: schemas.UserCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin)
):
    db_user = crud.get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    return crud.create_user(db=db, user=user)


# --- Subjects Management Endpoints (Admin only) ---
@app.post("/subjects/", response_model=schemas.Subject, dependencies=[Depends(require_admin)])
def create_subject(subject: schemas.SubjectCreate, db: Session = Depends(get_db)):
    db_subject = crud.get_subject_by_name(db, name=subject.name)
    if db_subject:
        raise HTTPException(status_code=400, detail="Subject name already exists")
    return crud.create_subject(db=db, subject=subject)

@app.get("/subjects/", response_model=List[schemas.Subject])
def read_subjects(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    subjects = crud.get_subjects(db, skip=skip, limit=limit)
    return subjects

# --- Results Upload Endpoint (Teacher+) ---
@app.post("/teachers/upload-results", response_model=schemas.UploadSummary)
def upload_results(
    subject_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_teacher)
):
    # Security checks
    if file.content_type not in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"]:
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload an Excel file.")
    if file.size > 5 * 1024 * 1024: # 5MB limit
        raise HTTPException(status_code=400, detail="File size exceeds the 5MB limit.")
        
    subject = crud.get_subject(db, subject_id)
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    summary, data = parse_student_results(file.file)
    
    if summary["errors"]:
        # We don't save anything if there are parsing errors
        raise HTTPException(status_code=400, detail={"message": "Errors found in the file", "errors": summary["errors"]})

    # This part can be moved to a background task for large files
    try:
        for record in data:
            crud.create_or_update_student(db, student_id=record["student_id"], name=record["student_name"])
            _, status_str = crud.create_or_update_result(
                db,
                student_id=record["student_id"],
                subject_id=subject_id,
                details=record["details"],
                total=record["total"]
            )
            if status_str == 'added':
                summary['added'] += 1
            else:
                summary['updated'] += 1

        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    return summary


# --- Public Student Search Endpoint ---
from fastapi import Request

@app.get("/students/search", response_model=schemas.StudentPublic)
def search_student(request: Request, id: str, db: Session = Depends(get_db)):
    # Rate limiting applied here
    rate_limiter(request.client.host)
    
    student = crud.get_student(db, student_id=id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student

# --- Reports Endpoint (Admin/Supervisor) ---
# For brevity, a full permission system is not implemented, using admin as an example
@app.get("/reports/subject/{subject_id}/stats", response_model=schemas.SubjectStats, dependencies=[Depends(require_admin)])
def get_subject_stats(subject_id: int, db: Session = Depends(get_db)):
    subject = crud.get_subject(db, subject_id=subject_id)
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
        
    results = db.query(models.Result).filter(models.Result.subject_id == subject_id).all()
    if not results:
        return schemas.SubjectStats(
            subject_id=subject_id,
            subject_name=subject.name,
            average=0, max_score=0, min_score=0, distribution={}
        )

    totals = [r.total for r in results]
    max_possible_score = 100 # Assuming a max score for calculating grades
    
    distribution = {"A (90+)": 0, "B (80-89)": 0, "C (70-79)": 0, "D (60-69)": 0, "F (<60)": 0}
    for total in totals:
        percent = (total / max_possible_score) * 100 if max_possible_score > 0 else 0
        if percent >= 90: distribution["A (90+)"] += 1
        elif percent >= 80: distribution["B (80-89)"] += 1
        elif percent >= 70: distribution["C (70-79)"] += 1
        elif percent >= 60: distribution["D (60-69)"] += 1
        else: distribution["F (<60)"] += 1
        
    return schemas.SubjectStats(
        subject_id=subject_id,
        subject_name=subject.name,
        average=round(sum(totals) / len(totals), 2),
        max_score=max(totals),
        min_score=min(totals),
        distribution=distribution
    )