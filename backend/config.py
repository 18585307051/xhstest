from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    # 数据库配置
    database_url: str = "sqlite:///./data.db"

    # JWT配置
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080  # 7天

    # 文件上传配置
    upload_dir: Path = Path("./uploads")
    max_file_size: int = 50 * 1024 * 1024  # 50MB
    allowed_extensions: set = {".csv", ".json"}

    # 大模型默认配置
    default_llm_model: str = "gemini-3-flash"
    default_llm_base_url: str = "http://127.0.0.1:8045/v1"
    default_llm_api_key: str = "sk-3408722146534b93a631e9512decd04d"

    # CORS配置
    cors_origins: list = ["http://localhost:5173", "http://localhost:3000"]

    class Config:
        env_file = ".env"

settings = Settings()

# 确保上传目录存在
settings.upload_dir.mkdir(parents=True, exist_ok=True)
