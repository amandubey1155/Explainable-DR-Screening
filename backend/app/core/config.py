from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    APP_NAME: str = "Explainable DR Screening Prototype"
    APP_ENV: str = "development"
    DEBUG: bool = True

    JWT_SECRET_KEY: str = "dev-only-secret-key-please-replace-with-64-chars-in-env"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_NAME: str = "dr_screening_db"
    DB_USER: str = "root"
    DB_PASSWORD: str = ""

    STORAGE_DIR: str = "./storage"
    MODEL_PATH: str = "./ai_model/saved_models/efficientnetb0_dr_v1.keras"
    MODEL_VERSION_TAG: str = "efficientnetb0_v1"

    CORS_ORIGINS: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def database_url(self) -> str:
        encoded_pw = quote_plus(self.DB_PASSWORD)
        return (
            f"mysql+pymysql://{self.DB_USER}:{encoded_pw}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )


settings = Settings()
