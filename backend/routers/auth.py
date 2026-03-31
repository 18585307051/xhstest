"""
认证路由
提供用户注册、登录、获取当前用户信息和登出功能
"""
from datetime import timedelta
from typing import Dict

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from database import get_db
from models import User
from schemas import (
    UserCreate,
    UserResponse,
    LoginRequest,
    Token,
    MessageResponse
)
from auth import hash_password, verify_password, create_access_token
from dependencies import get_current_user
from config import settings


router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="用户注册"
)
def register(user_data: UserCreate, db: Session = Depends(get_db)) -> User:
    """
    注册新用户

    - **username**: 用户名（3-50字符）
    - **password**: 密码（至少6字符）
    - **email**: 邮箱（可选）
    """
    # 检查用户名是否已存在
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )

    # 创建新用户
    new_user = User(
        username=user_data.username,
        password_hash=hash_password(user_data.password),
        email=user_data.email
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@router.post(
    "/login",
    response_model=Token,
    summary="用户登录"
)
def login(login_data: LoginRequest, db: Session = Depends(get_db)) -> Dict[str, str]:
    """
    用户登录

    - **username**: 用户名
    - **password**: 密码

    返回JWT访问令牌
    """
    # 查找用户
    user = db.query(User).filter(User.username == login_data.username).first()

    # 防止时序攻击：总是执行密码验证
    # 如果用户不存在，使用一个假的哈希值进行验证（耗时与真实验证相同）
    if user:
        password_valid = verify_password(login_data.password, user.password_hash)
    else:
        # 使用假的哈希值进行验证，防止通过响应时间判断用户是否存在
        dummy_hash = hash_password("dummy_password_for_timing_attack_prevention")
        password_valid = verify_password(login_data.password, dummy_hash)

    # 验证用户名和密码
    if not user or not password_valid:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 创建访问令牌
    access_token = create_access_token(data={"user_id": user.id})

    return {"access_token": access_token, "token_type": "bearer"}


@router.get(
    "/me",
    response_model=UserResponse,
    summary="获取当前用户信息"
)
def get_me(current_user: User = Depends(get_current_user)) -> User:
    """
    获取当前登录用户的信息

    需要Bearer Token认证
    """
    return current_user


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="用户登出"
)
def logout(current_user: User = Depends(get_current_user)) -> MessageResponse:
    """
    用户登出

    注意：由于使用无状态JWT，登出操作主要在前端处理（删除token）。
    此端点仅返回成功消息，用于保持API一致性。
    """
    return MessageResponse(message="登出成功", success=True)
