from pydantic_settings import BaseSettings
from pathlib import Path
import secrets

class Settings(BaseSettings):
    # 数据库配置
    database_url: str = "sqlite:///./app_new.db"

    # JWT配置
    secret_key: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080  # 7天

    # 文件上传配置
    upload_dir: Path = Path("./uploads")
    max_file_size: int = 50 * 1024 * 1024  # 50MB
    allowed_extensions: tuple = (".csv", ".json")

    # 大模型默认配置
    default_llm_model: str = "gemini-3-flash"
    default_llm_base_url: str = "http://127.0.0.1:8045/v1"
    default_llm_api_key: str = ""

    # CORS配置
    cors_origins: list = ["http://localhost:5173", "http://localhost:3000"]

    class Config:
        env_file = ".env"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 验证JWT密钥不能为空
        if not self.secret_key or self.secret_key.strip() == "":
            raise ValueError(
                "JWT_SECRET_KEY cannot be empty. "
                "Please set a secure JWT_SECRET_KEY in your .env file or environment variables. "
                "Generate one using: python -c 'import secrets; print(secrets.token_urlsafe(32))'"
            )

settings = Settings()
