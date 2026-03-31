import pytest
from database import engine, init_db, SessionLocal
from models import User, Task, Comment, UserSettings


@pytest.fixture(scope="function")
def db_session():
    """每个测试前清理数据库，测试后回滚"""
    init_db()
    db = SessionLocal()

    # 清理所有测试数据
    db.query(Comment).delete()
    db.query(Task).delete()
    db.query(User).delete()
    db.query(UserSettings).delete()
    db.commit()

    yield db
    db.rollback()
    db.close()


@pytest.fixture(scope="function")
def clean_db():
    """每个测试前重新初始化数据库"""
    init_db()


def test_database_connection():
    """测试数据库连接"""
    from sqlalchemy import text
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        assert result.fetchone()[0] == 1


def test_init_db(clean_db):
    """测试数据库初始化"""
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    assert "users" in tables
    assert "tasks" in tables
    assert "comments" in tables
    assert "user_settings" in tables


def test_user_model(db_session):
    """测试User模型"""
    user = User(
        username="testuser",
        password_hash="hashed_password",
        email="test@example.com"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.username == "testuser"


def test_task_model(db_session):
    """测试Task模型"""
    user = User(username="testuser2", password_hash="hash")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    task = Task(
        user_id=user.id,
        task_name="测试关键词",
        search_session_id="test-session-123",
        status="pending"
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    assert task.id is not None
    assert task.task_name == "测试关键词"
    assert task.status == "pending"


def test_cascade_delete_user_deletes_tasks(db_session):
    """测试级联删除：删除用户时，相关任务也被删除"""
    user = User(username="cascade_user", password_hash="hash")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    task = Task(
        user_id=user.id,
        task_name="测试级联",
        search_session_id="cascade-session",
        status="pending"
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    task_id = task.id
    user_id = user.id

    # 删除用户，应该级联删除任务
    db_session.delete(user)
    db_session.commit()

    # 验证用户已删除
    deleted_user = db_session.query(User).filter(User.id == user_id).first()
    assert deleted_user is None, "User should be deleted"

    # 验证任务也被级联删除
    deleted_task = db_session.query(Task).filter(Task.id == task_id).first()
    assert deleted_task is None, "Task should be cascade deleted"
