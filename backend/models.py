from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    email = Column(String(100))
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    tasks = relationship("Task", back_populates="user", cascade="all, delete-orphan")
    settings = relationship("UserSettings", back_populates="user", cascade="all, delete-orphan")

class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    task_name = Column(String(200), nullable=False)  # 搜索关键词
    search_session_id = Column(String(100), nullable=False)
    file_name = Column(String(255))
    file_path = Column(String(500))
    status = Column(String(20), default="pending")  # pending/analyzing/completed/failed
    total_count = Column(Integer, default=0)
    positive_count = Column(Integer, default=0)
    negative_count = Column(Integer, default=0)
    neutral_count = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    user = relationship("User", back_populates="tasks")
    comments = relationship("Comment", back_populates="task", cascade="all, delete-orphan")

    __table_args__ = (
        Index('ix_tasks_user_id', 'user_id'),
        Index('ix_tasks_session_id', 'search_session_id'),
    )

class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)

    # 笔记字段
    note_id = Column(String(50))
    note_type = Column(String(20))
    note_title = Column(String(500))
    note_desc = Column(Text)
    note_video_url = Column(String(500))
    note_time = Column(DateTime)
    note_user_id = Column(String(50))
    note_nickname = Column(String(100))
    note_avatar = Column(String(500))
    note_liked_count = Column(Integer)
    note_collected_count = Column(Integer)
    note_comment_count = Column(Integer)
    note_share_count = Column(Integer)
    note_ip_location = Column(String(100))
    note_image_list = Column(Text)  # JSON数组字符串
    note_tag_list = Column(Text)  # JSON数组字符串
    note_url = Column(String(500))
    note_source_keyword = Column(String(100))  # 搜索来源关键词
    search_session_id = Column(String(100))  # 搜索会话ID

    # 评论字段
    comment_id = Column(String(50))  # 移除unique约束，允许重复
    comment_content = Column(Text, nullable=False)
    comment_create_time = Column(DateTime)
    comment_ip_location = Column(String(100))
    comment_user_id = Column(String(50))
    comment_nickname = Column(String(100))
    comment_avatar = Column(String(500))
    comment_sub_comment_count = Column(Integer)
    comment_pictures = Column(Text)  # JSON数组字符串
    comment_parent_comment_id = Column(String(50))
    comment_like_count = Column(Integer, default=0)

    # 分析结果
    sentiment = Column(String(10))  # positive/negative/neutral
    keywords = Column(Text)  # 逗号分隔的关键词
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    task = relationship("Task", back_populates="comments")

    __table_args__ = (
        Index('ix_comments_task_id', 'task_id'),
        Index('ix_comments_sentiment', 'sentiment'),
        Index('ix_comments_comment_id', 'comment_id'),
    )

class UserSettings(Base):
    __tablename__ = "user_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    llm_model = Column(String(50), default="gemini-3-flash")
    custom_model_name = Column(String(100))  # 自定义模型名称
    llm_base_url = Column(String(500), default="http://127.0.0.1:8045/v1")
    llm_api_key = Column(String(255))
    enable_sentiment = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    user = relationship("User", back_populates="settings")
