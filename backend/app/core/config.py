from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_ENV: str = "development"
    DEBUG: bool = True

    # Server
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000

    # Database
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "systemticketing"

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "root"
    MINIO_SECRET_KEY: str = ""
    MINIO_BUCKET: str = "ticketing"
    MINIO_SECURE: bool = False

    # JWT
    SECRET_KEY: str = "changeme-dev-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24        # 1 hari
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Midtrans
    MIDTRANS_SERVER_KEY: str = "SB-Mid-server-XXXXXX"
    MIDTRANS_CLIENT_KEY: str = "SB-Mid-client-XXXXXX"
    MIDTRANS_IS_PRODUCTION: bool = False


    # Cookie
    COOKIE_NAME: str = "access_token"
    COOKIE_SECURE: bool = False     # True di production (HTTPS)
    COOKIE_SAMESITE: str = "lax"

    # CORS
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
