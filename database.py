from sqlalchemy import create_engine, inspect
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

# PostgreSQL (Docker)
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/foodshare")

# Для SQLite (раскомментируйте если нужно)
# DATABASE_URL = "sqlite:///./foodshare.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Создание всех таблиц в базе данных"""
    from models import Base
    Base.metadata.create_all(bind=engine)
    print("✅ База данных инициализирована")

def check_db_connection():
    """Проверка подключения к базе данных"""
    try:
        connection = engine.connect()
        connection.close()
        print("✅ Подключение к БД установлено")
        return True
    except Exception as e:
        print(f"❌ Ошибка подключения к БД: {e}")
        return False
