import pytest
from database import engine, init_db
from models import User, Task, Comment, UserSettings

def test_database_connection():
    """测试数据库连接"""
    from sqlalchemy import text
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        assert result.fetchone()[0] == 1

def test_init_db():
    """测试数据库初始化"""
    init_db()
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    assert "users" in tables
    assert "tasks" in tables
    assert "comments" in tables
    assert "user_settings" in tables

def test_user_model():
    """测试User模型"""
    init_db()
    from database import SessionLocal
    db = SessionLocal()

    user = User(
        username="testuser",
        password_hash="hashed_password",
        email="test@example.com"
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    assert user.id is not None
    assert user.username == "testuser"

    db.delete(user)
    db.commit()
    db.close()

def test_task_model():
    """测试Task模型"""
    init_db()
    from database import SessionLocal
    db = SessionLocal()

    user = User(username="testuser2", password_hash="hash")
    db.add(user)
    db.commit()
    db.refresh(user)

    task = Task(
        user_id=user.id,
        task_name="测试关键词",
        search_session_id="test-session-123",
        status="pending"
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    assert task.id is not None
    assert task.task_name == "测试关键词"
    assert task.status == "pending"

    db.delete(user)  # 级联删除
    db.commit()
    db.close()
