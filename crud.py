# app/crud.py
# ---
# - عمليات قاعدة البيانات (Create, Read, Update, Delete).
# - تُجرّد تفاعل الـ API مع نماذج SQLAlchemy.
# - كل دالة هنا تُعالج session الـ DB وتتعامل مع نموذج واحد أو أكثر.

from sqlalchemy.orm import Session
from . import models, schemas, auth

# --- User CRUD ---
def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = auth.get_password_hash(user.password)
    db_user = models.User(email=user.email, hashed_password=hashed_password, role=user.role)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# --- Subject CRUD ---
def get_subject_by_name(db: Session, name: str):
    return db.query(models.Subject).filter(models.Subject.name == name).first()
    
def get_subject(db: Session, subject_id: int):
    return db.query(models.Subject).filter(models.Subject.id == subject_id).first()

def create_subject(db: Session, subject: schemas.SubjectCreate):
    db_subject = models.Subject(name=subject.name)
    db.add(db_subject)
    db.commit()
    db.refresh(db_subject)
    return db_subject
    
def get_subjects(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Subject).offset(skip).limit(limit).all()

# --- Student & Result CRUD ---
def get_student(db: Session, student_id: str):
    return db.query(models.Student).filter(models.Student.id == student_id).first()
    
def create_or_update_student(db: Session, student_id: str, name: str):
    db_student = get_student(db, student_id)
    if db_student:
        db_student.name = name
    else:
        db_student = models.Student(id=student_id, name=name)
        db.add(db_student)
    # db.commit() and db.refresh() will be handled by the caller
    return db_student

def get_result(db: Session, student_id: str, subject_id: int):
    return db.query(models.Result).filter(
        models.Result.student_id == student_id,
        models.Result.subject_id == subject_id
    ).first()

def create_or_update_result(
    db: Session,
    student_id: str,
    subject_id: int,
    details: dict,
    total: int
):
    db_result = get_result(db, student_id, subject_id)
    status = "updated"
    if db_result:
        db_result.details = details
        db_result.total = total
    else:
        status = "added"
        db_result = models.Result(
            student_id=student_id,
            subject_id=subject_id,
            details=details,
            total=total
        )
        db.add(db_result)
    return db_result, status