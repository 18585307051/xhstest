import pytest
from pydantic import ValidationError
from backend.schemas import (
    UserCreate, UserResponse, Token,
    TaskCreate, TaskResponse, TaskStats,
    CommentResponse, KeywordsResponse,
    SettingsCreate, SettingsResponse, SettingsUpdate
)

def test_user_create_valid():
    """测试有效的用户创建模式"""
    user_data = {
        "username": "testuser",
        "password": "testpass123",
        "email": "test@example.com"
    }
    user = UserCreate(**user_data)
    assert user.username == "testuser"
    assert user.password == "testpass123"

def test_user_create_invalid():
    """测试无效的用户创建模式 - 密码太短"""
    with pytest.raises(ValidationError):
        UserCreate(username="test", password="123")

def test_token_schema():
    """测试Token模式"""
    token = Token(access_token="test-token", token_type="bearer")
    assert token.access_token == "test-token"
    assert token.token_type == "bearer"

def test_task_create():
    """测试任务创建模式"""
    task = TaskCreate(
        task_name="测试关键词",
        search_session_id="session-123"
    )
    assert task.task_name == "测试关键词"

def test_task_stats():
    """测试任务统计模式"""
    stats = TaskStats(
        total_count=100,
        positive_count=60,
        negative_count=20,
        neutral_count=20
    )
    assert stats.total_count == 100
    assert stats.positive_count == 60

def test_user_response():
    """测试用户响应模式"""
    user = UserResponse(
        id=1,
        username="testuser",
        email="test@example.com"
    )
    assert user.id == 1
    assert user.username == "testuser"

def test_task_response():
    """测试任务响应模式"""
    task = TaskResponse(
        id=1,
        user_id=1,
        task_name="测试任务",
        search_session_id="session-123",
        status="completed"
    )
    assert task.id == 1
    assert task.task_name == "测试任务"

def test_comment_response():
    """测试评论响应模式"""
    comment = CommentResponse(
        id=1,
        task_id=1,
        comment_id="comment-123",
        comment_content="这是一条测试评论",
        sentiment="positive"
    )
    assert comment.id == 1
    assert comment.comment_content == "这是一条测试评论"
    assert comment.sentiment == "positive"

def test_keywords_response():
    """测试关键词响应模式"""
    keywords = KeywordsResponse(
        keywords=["质量", "服务", "物流"]
    )
    assert keywords.keywords == ["质量", "服务", "物流"]

def test_settings_create():
    """测试设置创建模式"""
    settings = SettingsCreate(
        llm_model="gemini-3-flash",
        llm_base_url="http://127.0.0.1:8045/v1",
        llm_api_key="test-key"
    )
    assert settings.llm_model == "gemini-3-flash"

def test_settings_update():
    """测试设置更新模式"""
    settings = SettingsUpdate(
        llm_model="new-model"
    )
    assert settings.llm_model == "new-model"

def test_settings_response():
    """测试设置响应模式"""
    settings = SettingsResponse(
        id=1,
        user_id=1,
        llm_model="gemini-3-flash",
        llm_base_url="http://127.0.0.1:8045/v1",
        enable_sentiment=True
    )
    assert settings.id == 1
    assert settings.enable_sentiment is True
