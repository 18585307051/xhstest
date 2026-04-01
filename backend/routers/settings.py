"""
用户设置路由
管理用户配置，包括LLM设置等
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from database import get_db
from models import User, UserSettings
from schemas import SettingsCreate, SettingsUpdate, SettingsResponse, MessageResponse, TestLLMRequest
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
            custom_model_name=None,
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
        custom_model_name=settings_data.custom_model_name,
        llm_base_url=settings_data.llm_base_url or "https://api.openai.com/v1",
        llm_api_key=settings_data.llm_api_key,
        enable_sentiment=settings_data.enable_sentiment if settings_data.enable_sentiment is not None else True
    )
    db.add(settings)
    db.commit()
    db.refresh(settings)
    return settings


@router.get("/test", response_model=SettingsResponse, summary="测试获取设置")
def test_get_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> UserSettings:
    """测试获取设置"""
    settings = db.query(UserSettings).filter(
        UserSettings.user_id == current_user.id
    ).first()
    return settings


@router.put("", response_model=SettingsResponse, summary="更新用户设置")
def update_settings(
    settings_data: SettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> UserSettings:
    """更新用户设置"""
    print(f"[API DEBUG] Received: custom_model_name={repr(settings_data.custom_model_name)}")

    settings = db.query(UserSettings).filter(
        UserSettings.user_id == current_user.id
    ).first()

    if not settings:
        settings = UserSettings(user_id=current_user.id)
        db.add(settings)

    if settings_data.llm_model is not None:
        settings.llm_model = settings_data.llm_model
    if settings_data.custom_model_name is not None:
        print(f"[API DEBUG] Setting custom_model_name to: {repr(settings_data.custom_model_name)}")
        settings.custom_model_name = settings_data.custom_model_name
    if settings_data.llm_base_url is not None:
        settings.llm_base_url = settings_data.llm_base_url
    if settings_data.llm_api_key is not None:
        settings.llm_api_key = settings_data.llm_api_key
    if settings_data.enable_sentiment is not None:
        settings.enable_sentiment = settings_data.enable_sentiment

    print(f"[API DEBUG] Before commit: custom_model_name={repr(settings.custom_model_name)}")
    db.commit()
    db.refresh(settings)
    print(f"[API DEBUG] After commit: custom_model_name={repr(settings.custom_model_name)}")
    return settings


@router.post("/test-llm", response_model=MessageResponse, summary="测试LLM连接")
def test_llm_connection(
    test_data: TestLLMRequest,
    current_user: User = Depends(get_current_user)
) -> MessageResponse:
    """测试LLM API连接 - 直接使用请求参数，无需先保存"""
    if not test_data.llm_api_key:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="请输入API密钥")

    if not test_data.llm_base_url:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="请输入API地址")

    # 确定使用的模型
    model = test_data.llm_model
    if test_data.llm_model == "custom" and test_data.custom_model_name:
        model = test_data.custom_model_name

    if not model:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="请选择模型")

    # 实际测试LLM连接
    try:
        from openai import OpenAI
        client = OpenAI(
            base_url=test_data.llm_base_url,
            api_key=test_data.llm_api_key
        )

        # 发送简单的测试请求
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "测试"}],
            max_tokens=5
        )

        return MessageResponse(
            message=f"连接成功，使用模型: {model}",
            success=True
        )
    except ImportError:
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail="openai库未安装")
    except Exception as e:
        from fastapi import HTTPException
        error_msg = str(e)
        # 提供更友好的错误信息
        if "401" in error_msg or "403" in error_msg or "Incorrect API key" in error_msg:
            raise HTTPException(status_code=400, detail="API密钥无效")
        elif "timeout" in error_msg.lower():
            raise HTTPException(status_code=400, detail="连接超时，请检查API地址")
        elif "connection" in error_msg.lower():
            raise HTTPException(status_code=400, detail="无法连接到API服务器")
        elif "model" in error_msg.lower() or "does not exist" in error_msg:
            raise HTTPException(status_code=400, detail=f"模型 '{model}' 无效")
        else:
            raise HTTPException(status_code=400, detail=f"测试失败: {error_msg}")
