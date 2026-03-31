from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from config import settings

# SQLite需要check_same_thread=False，其他数据库不需要
_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(
    settings.database_url,
    connect_args=_connect_args
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db() -> Session:
    """数据库会话依赖"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """初始化数据库表"""
    from models import Base
    Base.metadata.create_all(bind=engine)
