from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from config import DB_PATH

DB_URL = f"sqlite:///{DB_PATH}"

# connect_args={"check_same_thread": False} обязателен для SQLite в FastAPI
engine = create_engine(
    DB_URL,
    connect_args={"check_same_thread": False},
    echo=False # Поставьте True, если хотите видеть все SQL-запросы в консоли
)

# Включаем поддержку каскадного удаления (ON DELETE CASCADE) в SQLite
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
