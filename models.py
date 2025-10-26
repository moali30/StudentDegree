# app/models.py
# ---
# - تعريف نماذج ORM (SQLAlchemy models) التي تمثل جداول قاعدة البيانات.
# - يتضمن: User, Student, Subject, Result, UploadLog.
# - يحدد العلاقات (relationships) والمفاتيح الأجنبية (Foreign Keys) بين الجداول.

import enum
from sqlalchemy import (
    Column, Integer, String, Enum, DateTime, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .db import Base

class UserRole(str, enum.Enum):
    admin = "admin"
    assistant_admin = "assistant_admin"
    teacher = "teacher"
    supervisor = "supervisor"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.teacher, nullable=False)

class Student(Base):
    __tablename__ = "students"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    results = relationship("Result", back_populates="student")

class Subject(Base):
    __tablename__ = "subjects"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    results = relationship("Result", back_populates="subject")

class Result(Base):
    __tablename__ = "results"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(String, ForeignKey("students.id"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    details = Column(JSON, nullable=False) # e.g., {"quizzes": {"Q1": 10}, "total": 10}
    total = Column(Integer, nullable=False, default=0)
    
    student = relationship("Student", back_populates="results")
    subject = relationship("Subject", back_populates="results")

class UploadLog(Base):
    __tablename__ = "upload_logs"
    id = Column(Integer, primary_key=True, index=True)
    uploader_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    summary = Column(JSON) # e.g., {"added": 5, "updated": 10, "errors": 0}