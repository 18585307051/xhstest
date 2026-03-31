"""
认证API集成测试
测试用户注册、登录、获取用户信息和登出
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, close_all_sessions
from sqlalchemy.pool import StaticPool


# 共享的测试引擎（使用文件数据库而不是内存数据库以避免多进程问题）
test_engine = create_engine(
    "sqlite:///./test_auth.db",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    """设置测试数据库"""
    from models import Base
    import os
    import time

    # 删除旧的测试数据库
    db_path = "./test_auth.db"
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except PermissionError:
            time.sleep(0.5)  # 等待文件释放
            try:
                os.remove(db_path)
            except:
                pass  # 忽略错误

    # 创建所有表
    Base.metadata.create_all(bind=test_engine)
    yield
    # 清理
    close_all_sessions()
    # 在Windows上可能无法立即删除文件
    test_engine.dispose()


@pytest.fixture(scope="function")
def client(setup_test_db):
    """测试客户端"""
    from main import app
    from database import get_db

    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


class TestUserRegistration:
    """测试用户注册"""

    def test_register_success(self, client):
        """测试成功注册新用户"""
        response = client.post(
            "/api/auth/register",
            json={
                "username": "testuser1",
                "password": "password123",
                "email": "test@example.com"
            }
        )
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == "testuser1"
        assert data["email"] == "test@example.com"
        assert "id" in data
        assert "password" not in data
        assert "password_hash" not in data

    def test_register_duplicate_username(self, client):
        """测试注册重复用户名"""
        client.post(
            "/api/auth/register",
            json={"username": "duplicate1", "password": "pass123"}
        )

        response = client.post(
            "/api/auth/register",
            json={"username": "duplicate1", "password": "pass456"}
        )
        assert response.status_code == 400
        assert "已存在" in response.json()["detail"]

    def test_register_short_password(self, client):
        """测试注册密码过短"""
        response = client.post(
            "/api/auth/register",
            json={"username": "shortpass", "password": "12345"}
        )
        assert response.status_code == 422

    def test_register_short_username(self, client):
        """测试注册用户名过短"""
        response = client.post(
            "/api/auth/register",
            json={"username": "ab", "password": "password123"}
        )
        assert response.status_code == 422

    def test_register_without_email(self, client):
        """测试不带邮箱注册"""
        response = client.post(
            "/api/auth/register",
            json={"username": "noemail", "password": "password123"}
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] is None


class TestUserLogin:
    """测试用户登录"""

    def test_login_success(self, client):
        """测试成功登录"""
        client.post(
            "/api/auth/register",
            json={"username": "loginuser1", "password": "loginpass123"}
        )

        response = client.post(
            "/api/auth/login",
            json={"username": "loginuser1", "password": "loginpass123"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, client):
        """测试错误密码登录"""
        client.post(
            "/api/auth/register",
            json={"username": "wrongpass1", "password": "correct123"}
        )

        response = client.post(
            "/api/auth/login",
            json={"username": "wrongpass1", "password": "wrong123"}
        )
        assert response.status_code == 401
        assert "错误" in response.json()["detail"]

    def test_login_nonexistent_user(self, client):
        """测试不存在的用户登录"""
        response = client.post(
            "/api/auth/login",
            json={"username": "nonexistent", "password": "anypassword"}
        )
        assert response.status_code == 401
        assert "错误" in response.json()["detail"]


class TestGetCurrentUser:
    """测试获取当前用户"""

    def test_get_me_success(self, client):
        """测试成功获取当前用户"""
        client.post(
            "/api/auth/register",
            json={"username": "meuser1", "password": "mepass123", "email": "me@example.com"}
        )
        login_response = client.post(
            "/api/auth/login",
            json={"username": "meuser1", "password": "mepass123"}
        )
        token = login_response.json()["access_token"]

        response = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "meuser1"
        assert data["email"] == "me@example.com"

    def test_get_me_no_token(self, client):
        """测试不带token获取当前用户"""
        response = client.get("/api/auth/me")
        assert response.status_code == 401

    def test_get_me_invalid_token(self, client):
        """测试无效token获取当前用户"""
        response = client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer invalid_token"}
        )
        assert response.status_code == 401


class TestLogout:
    """测试用户登出"""

    def test_logout_success(self, client):
        """测试成功登出"""
        client.post(
            "/api/auth/register",
            json={"username": "logoutuser1", "password": "logoutpass123"}
        )
        login_response = client.post(
            "/api/auth/login",
            json={"username": "logoutuser1", "password": "logoutpass123"}
        )
        token = login_response.json()["access_token"]

        response = client.post(
            "/api/auth/logout",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "登出成功" in data["message"]

    def test_logout_no_token(self, client):
        """测试不带token登出"""
        response = client.post("/api/auth/logout")
        assert response.status_code == 401


class TestAuthFlow:
    """测试完整的认证流程"""

    def test_complete_auth_flow(self, client):
        """测试注册 -> 登录 -> 获取用户 -> 登出"""
        # 1. 注册
        register_response = client.post(
            "/api/auth/register",
            json={
                "username": "flowuser1",
                "password": "flowpass123",
                "email": "flow@example.com"
            }
        )
        assert register_response.status_code == 201
        user_data = register_response.json()
        assert user_data["username"] == "flowuser1"

        # 2. 登录
        login_response = client.post(
            "/api/auth/login",
            json={"username": "flowuser1", "password": "flowpass123"}
        )
        assert login_response.status_code == 200
        token_data = login_response.json()
        token = token_data["access_token"]
        assert token_data["token_type"] == "bearer"

        # 3. 获取当前用户
        me_response = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert me_response.status_code == 200
        me_data = me_response.json()
        assert me_data["username"] == "flowuser1"
        assert me_data["email"] == "flow@example.com"

        # 4. 登出
        logout_response = client.post(
            "/api/auth/logout",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert logout_response.status_code == 200
        assert "成功" in logout_response.json()["message"]
