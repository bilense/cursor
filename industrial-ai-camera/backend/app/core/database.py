"""
Veritabanı bağlantı ve model tanımlamaları
"""
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator

from app.core.config import settings

# Veritabanı engine oluştur
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base model
Base = declarative_base()

# Metadata
metadata = MetaData()

def get_db() -> Generator[Session, None, None]:
    """
    Veritabanı session dependency
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()