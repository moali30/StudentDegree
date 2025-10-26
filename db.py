# app/db.py
# ---
# - إعداد اتصال قاعدة البيانات (Engine, SessionLocal) باستخدام SQLAlchemy.
# - يقرأ `DATABASE_URL` من متغيرات البيئة لدعم SQLite و PostgreSQL.
# - يوفر `Base` class لنماذج ORM.

import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(
    DATABASE_URL,
    # The 'check_same_thread' is needed only for SQLite.
    # It's a good practice to handle it conditionally.
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Dependency to get a DB session for each request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()