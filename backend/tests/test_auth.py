"""
认证模块单元测试
测试密码哈希和JWT令牌功能
"""
import pytest
from datetime import datetime, timedelta
from auth import hash_password, verify_password, create_access_token, decode_access_token


class TestPasswordHashing:
    """测试密码哈希功能"""

    def test_hash_password_returns_string(self):
        """测试哈希密码返回字符串"""
        password = "test_password_123"
        hashed = hash_password(password)
        assert isinstance(hashed, str)
        assert len(hashed) > 0
        # bcrypt哈希应该以$2b$开头
        assert hashed.startswith("$2b$")

    def test_hash_password_different_for_same_input(self):
        """测试相同密码每次哈希结果不同（盐值不同）"""
        password = "same_password"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        assert hash1 != hash2  # 由于盐值随机，哈希应该不同

    def test_verify_password_correct(self):
        """测试验证正确密码"""
        password = "correct_password"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """测试验证错误密码"""
        password = "correct_password"
        wrong_password = "wrong_password"
        hashed = hash_password(password)
        assert verify_password(wrong_password, hashed) is False


class TestJWTTokens:
    """测试JWT令牌功能"""

    def test_create_access_token_returns_string(self):
        """测试创建访问令牌返回字符串"""
        data = {"user_id": 1}
        token = create_access_token(data)
        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_access_token_with_expiration(self):
        """测试创建带过期时间的访问令牌"""
        data = {"user_id": 1}
        expires_delta = timedelta(minutes=30)
        token = create_access_token(data, expires_delta=expires_delta)
        assert isinstance(token, str)

    def test_decode_access_token_valid(self):
        """测试解码有效令牌"""
        user_id = 123
        data = {"user_id": user_id}
        token = create_access_token(data)
        decoded_id = decode_access_token(token)
        assert decoded_id == user_id

    def test_decode_access_token_with_extra_data(self):
        """测试解码包含额外数据的令牌"""
        user_id = 456
        data = {"user_id": user_id, "username": "testuser"}
        token = create_access_token(data)
        decoded_id = decode_access_token(token)
        assert decoded_id == user_id

    def test_decode_access_token_invalid(self):
        """测试解码无效令牌"""
        invalid_token = "invalid.token.string"
        decoded_id = decode_access_token(invalid_token)
        assert decoded_id is None

    def test_decode_access_token_empty(self):
        """测试解码空令牌"""
        decoded_id = decode_access_token("")
        assert decoded_id is None

    def test_decode_access_token_malformed(self):
        """测试解码格式错误的令牌"""
        malformed_token = "not-a-valid-jwt"
        decoded_id = decode_access_token(malformed_token)
        assert decoded_id is None
