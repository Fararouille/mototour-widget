"""
Configuration management for the IONOS Mototour Widget API
"""
from pydantic_settings import BaseSettings
from typing import Optional, List
import os


class Settings(BaseSettings):
    """API configuration settings"""

    # ============================================================
    # SQLite Database Settings
    # ============================================================
    sqlite_path: str = os.getenv(
        "SQLITE_PATH",
        os.getenv("DATABASE_URL", "./mototour.db")
    )

    # ============================================================
    # API Settings
    # ============================================================
    api_title: str = "IONOS Mototour Widget API"
    api_version: str = "1.0.0"
    api_description: str = "FastAPI service for motorcycle tour booking widget"

    # Server settings
    host: str = os.getenv("API_HOST", os.getenv("HOST", "0.0.0.0"))
    port: int = int(os.getenv("API_PORT", os.getenv("PORT", "8000")))
    reload: bool = os.getenv("API_RELOAD", os.getenv("RELOAD", "false")).lower() == "true"

    # ============================================================
    # CORS Settings
    # ============================================================
    cors_origins_raw: str = os.getenv(
        "CORS_ORIGINS",
        "http://localhost,http://127.0.0.1,http://localhost:5500,http://localhost:3000,http://localhost:8000"
    )
    cors_allow_origin_regex: Optional[str] = os.getenv(
        "CORS_ALLOW_ORIGIN_REGEX",
        r"^https://[a-z0-9-]+\.trycloudflare\.com$"
    )
    cors_allow_credentials: bool = True
    cors_allow_methods: List[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    cors_allow_headers: List[str] = ["*"]

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins_raw.split(",") if origin.strip()]

    # ============================================================
    # Authentication Settings
    # ============================================================
    admin_username: str = os.getenv("ADMIN_USERNAME", "admin")
    admin_password: str = os.getenv("ADMIN_PASSWORD", "admin123")
    jwt_secret: str = os.getenv("JWT_SECRET", "change-this-to-a-secure-secret-key")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    jwt_expiration_hours: int = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))

    # ============================================================
    # Pagination Settings
    # ============================================================
    default_page_size: int = 50
    max_page_size: int = 1000

    # ============================================================
    # Admin Import Settings
    # ============================================================
    import_api_key: str = os.getenv("IMPORT_API_KEY", "")

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


settings = Settings()
