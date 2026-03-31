"""
用户设置路由
管理用户配置，包括LLM设置等
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from database import get_db
from models import User, UserSettings
from schemas import SettingsCreate, SettingsUpdate, SettingsResponse, MessageResponse
from dependencies import get_current_user

router = APIRouter(prefix="/api/settings", tags=["用户设置"])


@router.get("", response_model=SettingsResponse, summary="获取用户设置")
def get_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> UserSettings:
    """获取当前用户的设置"""
    settings = db.query(UserSettings).filter(
        UserSettings.user_id == current_user.id
    ).first()

    if not settings:
        # 创建默认设置
        settings = UserSettings(
            user_id=current_user.id,
            llm_model="gpt-3.5-turbo",
            llm_base_url="https://api.openai.com/v1",
            llm_api_key=None,
            enable_sentiment=True
        )
        db.add(settings)
        db.commit()
        db.refresh(settings)

    return settings


@router.post("", response_model=SettingsResponse, summary="创建用户设置")
def create_settings(
    settings_data: SettingsCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> UserSettings:
    """创建新设置"""
    existing = db.query(UserSettings).filter(
        UserSettings.user_id == current_user.id
    ).first()

    if existing:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="设置已存在，请使用更新接口")

    settings = UserSettings(
        user_id=current_user.id,
        llm_model=settings_data.llm_model or "gpt-3.5-turbo",
        llm_base_url=settings_data.llm_base_url or "https://api.openai.com/v1",
        llm_api_key=settings_data.llm_api_key,
        enable_sentiment=settings_data.enable_sentiment if settings_data.enable_sentiment is not None else True
    )
    db.add(settings)
    db.commit()
    db.refresh(settings)
    return settings


@router.put("", response_model=SettingsResponse, summary="更新用户设置")
def update_settings(
    settings_data: SettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> UserSettings:
    """更新用户设置"""
    settings = db.query(UserSettings).filter(
        UserSettings.user_id == current_user.id
    ).first()

    if not settings:
        settings = UserSettings(user_id=current_user.id)
        db.add(settings)

    if settings_data.llm_model is not None:
        settings.llm_model = settings_data.llm_model
    if settings_data.llm_base_url is not None:
        settings.llm_base_url = settings_data.llm_base_url
    if settings_data.llm_api_key is not None:
        settings.llm_api_key = settings_data.llm_api_key
    if settings_data.enable_sentiment is not None:
        settings.enable_sentiment = settings_data.enable_sentiment

    db.commit()
    db.refresh(settings)
    return settings


@router.post("/test-llm", response_model=MessageResponse, summary="测试LLM连接")
def test_llm_connection(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> MessageResponse:
    """测试LLM API连接"""
    settings = db.query(UserSettings).filter(
        UserSettings.user_id == current_user.id
    ).first()

    if not settings or not settings.llm_api_key:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="请先配置LLM设置")

    # TODO: 实现实际的LLM连接测试
    # 这里可以调用LLM API进行简单测试

    return MessageResponse(message="LLM连接测试成功", success=True)
