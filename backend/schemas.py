"""
Pydantic模式定义
用于API请求和响应的数据验证和序列化
"""
from typing import Optional, List, Literal
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, EmailStr, field_validator


# ==================== 用户相关 ====================
class UserCreate(BaseModel):
    """用户创建模式"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, max_length=100, description="密码")
    email: Optional[EmailStr] = Field(None, description="邮箱")

    @field_validator('email', mode='before')
    @classmethod
    def empty_string_to_none(cls, v):
        if v == "" or v is None:
            return None
        return v


class UserResponse(BaseModel):
    """用户响应模式"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: Optional[str] = None
    created_at: Optional[datetime] = None


class LoginRequest(BaseModel):
    """登录请求模式"""
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


class Token(BaseModel):
    """Token响应模式"""
    access_token: str = Field(..., description="访问令牌")
    token_type: str = Field(default="bearer", description="令牌类型")


# ==================== 任务相关 ====================
class TaskCreate(BaseModel):
    """任务创建模式"""
    task_name: str = Field(..., min_length=1, max_length=200, description="搜索关键词")
    search_session_id: str = Field(..., min_length=1, max_length=100, description="搜索会话ID")


class TaskStats(BaseModel):
    """任务统计模式"""
    total_count: int = Field(default=0, ge=0, description="总评论数")
    positive_count: int = Field(default=0, ge=0, description="好评数")
    negative_count: int = Field(default=0, ge=0, description="差评数")
    neutral_count: int = Field(default=0, ge=0, description="中性评论数")


class TaskResponse(BaseModel):
    """任务响应模式"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    task_name: str
    search_session_id: str
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    status: Literal["pending", "processing", "completed", "failed"]
    total_count: int = 0
    positive_count: int = 0
    negative_count: int = 0
    neutral_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ==================== 评论相关 ====================
class KeywordItem(BaseModel):
    """关键词项模式"""
    keyword: str = Field(..., description="关键词")
    count: int = Field(default=1, ge=0, description="出现次数")


class CommentResponse(BaseModel):
    """评论响应模式"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int

    # 笔记字段
    note_id: Optional[str] = None
    note_type: Optional[str] = None
    note_title: Optional[str] = None
    note_desc: Optional[str] = None
    note_video_url: Optional[str] = None
    note_time: Optional[datetime] = None
    note_user_id: Optional[str] = None
    note_nickname: Optional[str] = None
    note_avatar: Optional[str] = None
    note_liked_count: Optional[int] = None
    note_collected_count: Optional[int] = None
    note_comment_count: Optional[int] = None
    note_share_count: Optional[int] = None
    note_ip_location: Optional[str] = None
    note_image_list: Optional[str] = None
    note_tag_list: Optional[str] = None
    note_url: Optional[str] = None
    note_source_keyword: Optional[str] = None
    search_session_id: Optional[str] = None

    # 评论字段
    comment_id: Optional[str] = None
    comment_content: Optional[str] = None
    comment_create_time: Optional[datetime] = None
    comment_ip_location: Optional[str] = None
    comment_user_id: Optional[str] = None
    comment_nickname: Optional[str] = None
    comment_avatar: Optional[str] = None
    comment_sub_comment_count: Optional[int] = None
    comment_pictures: Optional[str] = None
    comment_parent_comment_id: Optional[str] = None
    comment_like_count: Optional[int] = None

    # 分析结果
    sentiment: Optional[Literal["positive", "negative", "neutral"]] = None
    keywords: Optional[str] = None
    created_at: Optional[datetime] = None


class CommentListResponse(BaseModel):
    """评论列表响应模式"""
    total: int = Field(..., ge=0, description="总数")
    items: List[CommentResponse] = Field(default_factory=list, description="评论列表")


class KeywordsResponse(BaseModel):
    """关键词响应模式"""
    keywords: List[str] = Field(default_factory=list, description="关键词列表")


# ==================== 设置相关 ====================
class SettingsCreate(BaseModel):
    """设置创建模式"""
    llm_model: Optional[str] = Field(None, max_length=50, description="LLM模型")
    custom_model_name: Optional[str] = Field(None, max_length=100, description="自定义模型名称")
    llm_base_url: Optional[str] = Field(None, max_length=500, description="LLM基础URL")
    llm_api_key: Optional[str] = Field(None, max_length=255, description="LLM API密钥")
    enable_sentiment: Optional[bool] = Field(None, description="是否启用情感分析")


class SettingsUpdate(BaseModel):
    """设置更新模式"""
    llm_model: Optional[str] = Field(None, max_length=50, description="LLM模型")
    custom_model_name: Optional[str] = Field(None, max_length=100, description="自定义模型名称")
    llm_base_url: Optional[str] = Field(None, max_length=500, description="LLM基础URL")
    llm_api_key: Optional[str] = Field(None, max_length=255, description="LLM API密钥")
    enable_sentiment: Optional[bool] = Field(None, description="是否启用情感分析")

    @field_validator('custom_model_name', mode='before')
    @classmethod
    def preserve_custom_model_name(cls, v):
        """保留自定义模型名称，包括空字符串"""
        if v == "":
            return ""  # 保留空字符串，不转换为 None
        return v


class SettingsResponse(BaseModel):
    """设置响应模式"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    llm_model: str
    custom_model_name: Optional[str] = None
    llm_base_url: str
    llm_api_key: Optional[str] = None
    enable_sentiment: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ==================== 通用响应 ====================
class UploadResponse(BaseModel):
    """文件上传响应模式"""
    filename: str = Field(..., description="文件名")
    file_path: str = Field(..., description="文件路径")
    size: int = Field(..., ge=0, description="文件大小")


class MessageResponse(BaseModel):
    """消息响应模式"""
    message: str = Field(..., description="消息内容")
    success: bool = Field(default=True, description="是否成功")


class TestLLMRequest(BaseModel):
    """LLM测试请求模式"""
    llm_model: str = Field(..., description="LLM模型")
    custom_model_name: Optional[str] = Field(None, description="自定义模型名称")
    llm_base_url: str = Field(..., description="LLM基础URL")
    llm_api_key: str = Field(..., description="LLM API密钥")
